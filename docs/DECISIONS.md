# Decisions

What was chosen and why. The five decisions the brief asks about are marked brief 1 to brief 5.

| # | Decision | Choice |
| --- | --- | --- |
| D1 | Repository | One monorepo |
| D2 | Data access | SQLAlchemy 2 with sync sessions, plus Alembic; async only for the live stream |
| D3 | IDs | Text keys; seed ids kept; new ids like i100 from sequences starting at 100 |
| D4 | Time storage | UTC instants (`timestamptz`); `date` for weeks and due dates |
| D5 | The clock | Anchored at APP_NOW in the app; fixed in tests and the report |
| D6 | Rules | One module of pure functions, shared by the API, the report and the tests |
| D7 | Source links (brief 1) | Concrete nullable columns with composite foreign keys |
| D8 | Scores | One row per Measurable and week, `NUMERIC NOT NULL`; no row means no score |
| D9 | API style (brief 2) | REST under /api/teams/{team_id}, action endpoints, OpenAPI |
| D10 | Sign-in | Seeded user picker, signed httpOnly cookie |
| D11 | Authorization | One access check with levels; every query scoped by team; 404 or 403 |
| D12 | Addresses | One origin through a Caddy gateway |

## Notes

- **D2.** Sync code is the simplest to explain line by line, and the load here is small. The exception is the live stream. Each open tab holds a connection for the whole meeting and would tie up one of FastAPI's ~40 worker threads, so the stream endpoint and the Postgres listener are async.
- **D12.** Separate URLs with CORS would work in a browser on the host, because cookies ignore ports. They break inside the Playwright container. There the web app and the API are different hosts (`web`, `api`), so the browser treats them as different sites and refuses the `SameSite=Lax` session cookie. Next.js rewrites would also give one origin, but they can buffer the live stream.
- **Naming.** The product is called Roundtable. It avoids Ninety's and EOS's brand names; their terms appear only as feature names, such as Scorecard, Rocks and IDS.
