# Decisions

What was chosen and why. The five decisions the brief asks about are marked brief 1 to brief 5.

| # | Decision | Choice |
| --- | --- | --- |
| D1 | Repository | One monorepo |
| D2 | Data access | SQLAlchemy 2 with sync sessions, plus Alembic; async only for the live stream |
| D3 | IDs | Text keys; seed ids kept; new ids like i100 from sequences starting at 100 |
| D4 | Time storage | UTC instants (`timestamptz`); `date` for weeks and due dates |
| D5 | The clock | In the app, starts at APP_NOW or at the newest time already recorded, whichever is later, then ticks; fixed in tests and the report |
| D6 | Rules | One module of pure functions, shared by the API, the report and the tests |
| D7 | Source links (brief 1) | Concrete nullable columns with composite foreign keys |
| D8 | Scores | One row per Measurable and week, `NUMERIC NOT NULL`; no row means no score |
| D9 | API style (brief 2) | REST under /api/teams/{team_id}, action endpoints, OpenAPI |
| D10 | Sign-in | Seeded user picker, signed httpOnly cookie |
| D11 | Authorization | One access check with levels; every query scoped by team; 404 or 403 |
| D12 | Addresses | One origin through a Caddy gateway |
| D13 | Live transport (brief 3) | Server-sent events |
| D14 | Event fan-out | Postgres LISTEN and NOTIFY |
| D15 | Event content | Change hints; full state for the meeting |
| D16 | Meeting state (brief 3) | Stored in Postgres; browsers draw the timer from server time |
| D17 | Meeting races | Compare-and-set; one active meeting per team |
| D18 | No duplicate Issues (brief 4) | Partial unique index with ON CONFLICT |
| D19 | Unchanging summaries (brief 5) | JSON snapshot written when the meeting ends |
| D20 | "During the meeting" | The team's Issues solved and To-Dos created between the meeting's start and end |
| D21 | Ratings | Attending Admins and Team Members, in Conclude, changeable until the end |
| D22 | To-Do owners | Any Admin, plus the team's Team Members; Observers own nothing |
| D23 | Report edge cases | Current week counted; current-quarter Rocks; plain-string sorting |
| D25 | Score editing | Admins and Team Members edit any of the 13 weeks; empty clears; a save made from an outdated value is refused (D30) |
| D26 | Make it an Issue | Off-track cells only, re-checked on the server; titled after the Measurable and week; owned by the clicker |
| D27 | To-Dos on solved Issues | Allowed |
| D28 | Frontend data | Client components with TanStack Query; types and a client generated from OpenAPI; react-hook-form with zod; npm |
| D29 | Tests | pytest on real Postgres, Playwright in Docker, `make test` runs everything in Docker, CI on every push |
| D24 | Seed and reset | Startup seeds only an empty database; `make seed` adds missing seed rows and `make reset` empties and reseeds, both on purpose; the rules report uses its own fresh database |
| D30 | Bonus work | Lost-update protection for scores and Issue priority, then a note on supporting 1,000 companies |

## Notes

- **D2.** Sync code is the simplest to explain line by line, and the load here is small. The exception is the live stream. Each open tab holds a connection for the whole meeting and would tie up one of FastAPI's ~40 worker threads, so the stream endpoint and the Postgres listener are async.
- **D5.** A restart never moves the clock backward. If every start began at APP_NOW, new writes after a restart would land before earlier ones, and the database refuses those: an Issue solved before it was created, a To-Do done before it was made, a meeting that ends before it starts. The API would answer 500 until time caught up. Saving the first start time instead was rejected, because the app's date would then move a day for every real day the stack runs, and the Scorecard's current week would move with it. A fresh database still starts exactly at APP_NOW, and a test checks that every timestamp column in the schema is considered.
- **D11.** An Admin reaches every team in their own company and never another company's: in the access check, in their list of teams and as an eligible To-Do owner. The seed has one company; a test adds a second to prove the boundary.
- **D12.** Separate URLs with CORS would work in a browser on the host, because cookies ignore ports. They break inside the Playwright container. There the web app and the API are different hosts (`web`, `api`), so the browser treats them as different sites and refuses the `SameSite=Lax` session cookie. Next.js rewrites would also give one origin, but they can buffer the live stream.
- **D13.** Over plain HTTP a browser opens at most six connections per site, and each open stream holds one, so a few open tabs can starve every other request. A tab that is hidden closes its stream and reconnects when shown, refetching on reconnect so nothing is missed.
- **D24.** A restart never changes data. A seed that ran on every start would bring back a seeded score someone had cleared, because clearing a score deletes its row (D8).
- **D30.** Every score and Issue carries a version number. A save states the version it started from and is applied only if the row still has it; otherwise the API answers 409 and says who changed it to what. Versions come from one shared sequence rather than a counter per row, so a score that is cleared and entered again never reuses an old version, and a stale screen can't match it by accident. Solving an Issue moves its version too.
- **Seeded rows.** Edit history the seed doesn't have stays empty: a seeded score's `updated_at` and `updated_by`, and a seeded rating's `updated_at`. A check keeps a score's two fields set together. Attendance the seed does have gets the meeting's start as `joined_at`.
- **Summaries.** The rule that an ended meeting always has a summary arrives in a second migration, together with the code that computes summaries, because the seeded meetings need theirs first.
- **Migrations.** Written by hand as the single source of truth for constraints, because Alembic's autogenerate misses partial indexes and some checks. `app/models.py` holds only columns and keys.
- **Ports.** Only the gateway's 8080 is published. The database has no host port, so nothing can clash with other software on the machine; `make psql` opens a SQL prompt.
- **Container user.** The API runs as a non-root user.
- **Frontend.** shadcn/ui on Radix with a warm theme: an off-white page, white panels, and orange kept for the one main action on a screen. Light mode only; Inter for text. A left sidebar holds the team switcher, the page's sections and the account menu, and folds into a top bar on narrow screens. Pages: `/` (sign-in), `/teams/[teamId]` (Team page), `/teams/[teamId]/meeting`. In development, `make dev` runs `next dev` on the host behind the gateway, so the address, the cookies and the live stream match production.
- **Naming.** The product is called Roundtable. It avoids Ninety's and EOS's brand names; their terms appear only as feature names, such as Scorecard, Rocks and IDS.
