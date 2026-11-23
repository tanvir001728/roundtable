# Working agreement for AI assistants in this repo

- Stack: FastAPI (Python 3.12, uv), SQLAlchemy 2, Alembic, Postgres 16; Next.js with TypeScript, shadcn/ui and Tailwind; a Caddy gateway; Docker Compose.
- The owner reviews every diff before it is committed. Keep changes small.
- Work one small piece at a time: agree what done means, write the test first where practical, then stop for review. Build nothing on a decision that isn't confirmed in `docs/DECISIONS.md`.
- Comments: only where something is critically non-obvious, one short line. No docstrings that restate a name, and no comments that narrate what the code does.
- Time: never call `datetime.now()` or `date.today()`; take time from the injected clock. Instants are UTC `timestamptz`; weeks and due dates are `date` values in America/Chicago.
- Numbers: scores are `Decimal`; round with the `half_up` helper, never `round()`.
- Security: every team route goes through the access dependency, and every query filters by `team_id`.
- Schema: migrations in `api/alembic/versions` are written by hand and are the source of truth for constraints.
- Decisions live in `docs/DECISIONS.md`.
- Ask before adding dependencies, changing API shapes, or editing `seed/seed.json`.
