# Decision record

## 1. Data model and source links

**Choice.** One Postgres table per entity.
- A score is one row per Measurable and week; no row means no score.
- An Issue made from a Scorecard cell stores `source_measurable_id` and `source_week_start`. A To-Do made from an Issue stores `source_issue_id`.
- Composite foreign keys (`source_measurable_id, team_id` and `source_issue_id, team_id`) refuse a link to another team's record.
- Checks keep a source complete and its week a Monday.
- Instants are UTC; weeks and due dates are dates in the company's time zone.

**Why.** Every link is a real foreign key that the database enforces and that joins can use.

**Tradeoffs.** A generic `source_type` and `source_id` pair would accept new kinds of source without a migration, but no foreign key could enforce it. Each new source kind costs one column and one key.

## 2. API design

**Choice.** REST under `/api/teams/{team_id}/…`: 28 endpoints, documented with OpenAPI at `/api/docs`, which the web app's TypeScript types are generated from.
- Resources handle edits, such as `PUT …/scores/{week}`.
- Action endpoints handle events, such as `POST …/issues/{id}/solve`.
- One access check answers 404 for a team you can't see and 403 for an action your role can't take.
- Errors share one problem-details format, and edits from a stale version get 409.

**Why.** Every rule is enforced once, on the server, and the browser can't drift from the contract.

**Tradeoffs.** GraphQL would need fewer requests per page, but adds per-field authorization for a few screens. Action endpoints are less pure REST, but solving and advancing carry rules a generic update can't express.

## 3. Real-time transport and meeting state

**Choice.** Server-sent events, one stream per team.
- Each write calls `pg_notify` inside its transaction, so the event goes out only after the commit.
- Every API process listens and forwards events to its browsers.
- Events are hints, and the browser refetches the section that changed. Meeting events carry the whole meeting state.
- The meeting is a database row (section, section start, facilitator, start and end), and browsers compute the timer from the server's clock.
- A reconnecting browser opens the stream first, then refetches, so no change is missed.
- Compare-and-set stops a double click from skipping a section.

**Why.** Writes already go through REST, so one-way push is enough. State in the database survives restarts, and any process can serve any browser.

**Tradeoffs.** WebSockets add a second, two-way path to secure. Polling is either slow or wasteful. Over HTTP/1.1 each stream holds one of a browser's six connections per site, so hidden tabs close theirs.

## 4. No duplicate Issues

**Choice.** A partial unique index allows one open Issue per cell: `(source_measurable_id, source_week_start) WHERE solved_at IS NULL`. Make it an Issue runs `INSERT … ON CONFLICT DO NOTHING RETURNING`. The first click gets 201, and every other click gets 200 with the same Issue.

**Why.** The database decides, so the rule holds across processes and retries. A test fires 10 simultaneous clicks and gets exactly one Issue.

**Tradeoffs.** Checking in the app before inserting races. A lock makes every click wait in line. An index without the `WHERE` would block a new Issue after the old one is solved.

## 5. Unchanging meeting summaries

**Choice.** Ending a meeting computes the summary once and stores it as JSON on the meeting row, in the same transaction. It holds the last closed week's statuses, the Issues solved and To-Dos created during the meeting, the attendees and the rating. A constraint requires every ended meeting to have one.

**Why.** Later edits can't rewrite a past meeting, at the cost of one small column.

**Tradeoffs.** Recomputing from live data would quietly change old summaries. Event sourcing or history tables could rebuild any past view, but every write would have to record its history. The snapshot stores ids, so a renamed Measurable shows its new name.

All 30 decisions: [DECISIONS.md](DECISIONS.md).
