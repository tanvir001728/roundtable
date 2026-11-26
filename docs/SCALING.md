# Supporting 1,000 companies

## 1. Requirements

- Every company gets the same product, with its own time zone and no visibility into any other company.
- A change reaches every attendee in a meeting within 1 second at the 95th percentile.
- Meeting state survives restarts and database failover, and no edit is silently lost (D30).

## 2. Estimates

| Quantity | Estimate | Working |
| --- | --- | --- |
| Teams and seats | 10,000 teams, 80,000 seats | 10 teams per company, 8 people per team |
| People | ~60,000 | most people sit on 1–2 teams |
| Meetings | 10,000 a week | one weekly meeting per team |
| Meetings at peak | ~1,500 at once | the busiest 90 minutes hold about 15% of the week's meetings |
| Live streams at peak | ~15,000; plan for **20,000** | 1,500 meetings × 8 attendees, plus ~3,000 other open tabs |
| Writes at peak | ~20 a second; plan for **100** | ~40 writes per meeting over 90 minutes is 11 a second, plus score entry |
| Reads at peak | ~200 a second; plan for **1,000** | each write makes ~8 viewers refetch one section, plus page loads |
| Data | ~3 GB a year | 5.2M scores, 2.6M Issues, 3.6M To-Dos, 0.5M meetings |

## 3. Capacity assumptions

| Unit | Assumption |
| --- | --- |
| One API process | ~100 reads a second of the heaviest section (the Scorecard: ~7 KB of JSON from a few indexed queries). Python uses about one core per process |
| One open live stream | ~40 KB in the API (an idle async task) and ~100 KB in the proxy (two sockets and their buffers) |
| Postgres primary, 4 vCPU and 16 GB | thousands of indexed reads and hundreds of small writes a second, with all the data in memory |
| Heaviest read | ~10 ms inside the API |

## 4. Design

```mermaid
flowchart LR
    U["~20,000 open tabs"] -->|"HTTPS, HTTP/2"| LB["Load balancer<br/>TLS, routes /api"]
    LB --> WEB["Web: Next.js<br/>2 instances"]
    LB --> API["API: FastAPI<br/>12 processes<br/>~1,700 streams each"]
    API -->|"pooled queries"| PGB["PgBouncer<br/>~30 server connections"]
    PGB --> PG[("Postgres primary<br/>4 vCPU, 16 GB")]
    API -.->|"LISTEN, one direct connection each"| PG
    PG -.->|"streaming replication"| SB[("Standby")]
```

Today's stack has the same shape with one of each, so scaling means adding instances, not redesigning.

- **API: 12 processes.** 1,000 reads a second at ~100 each keeps 10 busy. Twelve leave room for one server to restart, for example 6 servers with 2 processes each. Each process holds ~1,700 streams, about 70 MB.
- **Load balancer.** 20,000 streams at ~100 KB is about 2 GB of proxy memory, so either two proxy instances or a managed load balancer. HTTP/2 lets a browser's tabs share one connection.
- **Postgres: one primary and a standby.** 100 writes and 1,000 indexed reads a second is light work, and 3 GB a year fits in memory. No sharding and no read replicas.
- **Connections.** 12 processes × 15 pooled connections + 12 listeners = 192, almost twice Postgres's default limit of 100. PgBouncer in transaction mode cuts the pooled side to ~30. The LISTEN connections connect directly, because LISTEN needs a session that PgBouncer's transaction mode doesn't keep.
- **Tenancy.** Shared database, shared tables. Every team and user already carries `company_id`, and Admins are limited to their own company's teams (D11). A database per company would mean 1,000 databases to migrate and connect to, for no gain at 3 GB a year.

## 5. The live update path

```mermaid
sequenceDiagram
    participant B as Blake's browser
    participant A1 as API process 1
    participant DB as Postgres
    participant A7 as API process 7
    participant C as Casey's browser
    B->>A1: PUT score (version 80)
    A1->>DB: UPDATE where version = 80, plus pg_notify in the same transaction
    DB-->>A1: commit
    DB-->>A7: NOTIFY, delivered only after the commit
    A7-->>C: event "scores", a hint with no data
    C->>A7: GET scorecard
    A7-->>C: the new scorecard, ~10 ms
```

Casey's stream can live on any process, because every process listens. At 100 events a second, 12 listeners get 1,200 deliveries a second, which NOTIFY handles easily.

## 6. Where it breaks first

| Risk | Size | Fix |
| --- | --- | --- |
| Reconnect storm on deploy | Restarting everything drops 20,000 streams. Each reconnects and refetches ~6 sections: 120,000 requests | Restart one process at a time (~1,700 streams, ~10,000 requests), and wait a random 0–20 s before reconnecting. That keeps it near 500 requests a second |
| Events lost during database failover | Every event sent while a listener reconnects is lost for that process's ~1,700 browsers | When a listener reconnects, it sends its browsers a "resync" hint, and they refetch |
| Browser connection limit | Over HTTP/1.1, each open tab uses 1 of only 6 connections per site | HTTP/2 at the load balancer. Hidden tabs already give theirs back (D13) |
| Migrations that rewrite tables | Migration 0003 rewrites all 5M score rows under a lock | Add the column as nullable, backfill in batches, then add the default and `NOT NULL` |
| One noisy company | One import or script could flood the API | Per-company rate limits |

## 7. Code changes, in order

1. Look up the time zone from the team's own company. Today `company_zone()` reads the single company row.
2. Add indexes that lead with `team_id` on Measurables and memberships. Open Issues and To-Dos already have one.
3. Send the resync hint after a listener reconnects, and add the random reconnect delay in the browser.
4. Run production on the real clock. APP_NOW stays for demos and tests.

## 8. When to go further

| Signal | Next step |
| --- | --- |
| More than ~1,000 events a second, or more than ~30 API processes, since every process receives every event | Fan events out through Redis or NATS, one channel per team |
| Report or summary queries slowing live reads | A read replica for reporting |
| Around 10,000 companies | Shard by company. Every row already belongs to exactly one company through its team |
