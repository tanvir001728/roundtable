# Roundtable

[![test](https://github.com/tanvir001728/roundtable/actions/workflows/test.yml/badge.svg)](https://github.com/tanvir001728/roundtable/actions/workflows/test.yml)

Roundtable is where a leadership team runs its week: one page with the team's Scorecard of weekly numbers, Rocks, To-Dos and Issues, and a live weekly meeting that keeps every browser in sync, from the first agenda item to the closing rating.

Stack: Next.js with TypeScript, shadcn/ui and Tailwind · FastAPI · Postgres with Alembic migrations · a Caddy gateway · Docker Compose.

## Run it

```bash
docker compose up --build
```

Open http://localhost:8080 and pick who you are:
- Avery Admin: every team.
- Blake Brooks, Casey Cho and the other Team Members: their own teams.
- Ellis Evans and Gray Green: Observers, read-only.

The seed loads on the first start, and restarts never change data. The API's interactive docs are at http://localhost:8080/api/docs.

| Command | What it does |
| --- | --- |
| `make test` | Every test suite, in Docker (below) |
| `make report` | Prints the rules report as JSON for a freshly seeded database; `make report APP_NOW=2026-11-18T15:00:00Z` runs it at another moment |
| `make reset` | Empties the database and loads the seed again |
| `make seed` | Adds any missing seed rows, without touching existing ones |
| `make e2e` | Only the two-browser tests |
| `make dev` | The web app in dev mode on the host, behind the same gateway |

## Tests

`make test` needs only Docker, and GitHub Actions runs it on every push. It runs three suites:
1. **Rule and API tests:** 142 tests in pytest, against a real Postgres.
   - Every rule, with boundary cases: daylight saving weeks, half-up rounding, the 90% target, Issue order, ratings.
   - Role and team boundaries: a Team Member reading another team gets 404, an Observer's write gets 403, and every write route is walked to prove it.
   - Concurrency: 10 simultaneous Make it an Issue clicks create exactly one Issue, and 10 saves from the same version let exactly one through.
2. **The web app's types, lint and formatting.**
3. **Two browsers in Playwright:** a facilitator moves through the meeting while a second browser follows within 3 seconds, rates it, and both see the summary. A score saved in one browser also appears in the other.

**Fixtures and clock.**
- Every API test starts from a database emptied and reloaded from `seed/seed.json`.
- Time comes from an injected clock. Tests and the rules report use a fixed clock at `APP_NOW`, which defaults to 2026-11-11T15:00:00Z.
- The running app starts its clock at `APP_NOW`, or at the newest time already recorded if that is later, and lets it tick.
- The Playwright tests start their own copy of the stack with a fresh database and remove it afterwards, so your data is never touched.

**Failure artifact.** [`docs/artifacts/e2e-failure-trace.zip`](docs/artifacts/e2e-failure-trace.zip) is a Playwright trace from a deliberately broken expectation. Open it with `npx playwright show-trace docs/artifacts/e2e-failure-trace.zip`.

## Rules report

`make report` prints every computed value as JSON. It runs against its own throwaway database, freshly seeded, so your data never affects it. Its output at the default `APP_NOW` is committed as [`rules_report.json`](rules_report.json).

## Assumptions

- One company, in America/Chicago. A week runs Monday to Sunday in that zone, and the last closed week is the full week before the current one.
- "During the meeting" means between the meeting's start and its end: the team's Issues solved and To-Dos created in that window.
- The report counts the current week with its real numbers, lists the current quarter's Rocks, and sorts id lists as plain strings.
- Clearing a score deletes it. A To-Do can be owned by any Admin or by one of the team's Team Members, and can be added to a solved Issue.
- Make it an Issue works only on off-track cells. The server re-checks this, titles the Issue after the Measurable and week, and makes the person who clicked its owner.

## Known limitations

- Sign-in is a picker of the seeded people, with no passwords.
- There is no meeting history page. Attendees see the summary when a meeting ends, and the API returns any ended meeting's summary.
- Over plain HTTP a browser allows six connections per site, and each visible tab's live stream uses one. Hidden tabs give theirs back and catch up when shown. HTTPS with HTTP/2 would remove the limit.
- Events sent while the API's database listener is reconnecting are not redelivered. Browsers catch up on their next reconnect or change.
- Time zone handling assumes one company. [`docs/SCALING.md`](docs/SCALING.md) covers what changes for many.
- There is no audit trail of edits.

## Design

- [`docs/decision-record.md`](docs/decision-record.md): the five main decisions, with their tradeoffs.
- [`docs/DECISIONS.md`](docs/DECISIONS.md): all 30 decisions.
- [`docs/SCALING.md`](docs/SCALING.md): supporting 1,000 companies.

## AI tools used

I built Roundtable with Claude Code (Anthropic's Claude) as a pair programmer.
- **Where it helped:** comparing options for each decision, writing code and tests, debugging, and drafting these docs.
- **What stayed with me:** I made every decision, reviewed each change before committing it, and ran the checks myself.

Three moments where that review mattered:
- **A constraint that let NULL through.** The first version of "a solved Issue needs a note" passed a NULL note, because a CHECK passes when its result is NULL. The raw-SQL constraint tests caught it, and the fix requires the note explicitly.
- **Rules I set.** The API container must run as a non-root user, and a restart must never change data. The first draft reseeded on every start, which would have brought back scores someone had cleared.
- **The clock running backwards.** Restarting the API reset its clock to `APP_NOW`, so solving an Issue created earlier broke a database constraint. I chose to start the clock at the newest recorded time instead (D5).
