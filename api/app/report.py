"""The rules report: every rule, computed on a freshly seeded scratch database."""

import argparse
import json
import uuid
from collections.abc import Iterator
from contextlib import contextmanager
from dataclasses import asdict
from datetime import UTC, date, datetime
from pathlib import Path
from typing import Any
from zoneinfo import ZoneInfo

from alembic.config import Config
from sqlalchemy import create_engine, select, text
from sqlalchemy.engine import make_url
from sqlalchemy.orm import Session

from alembic import command
from app import models as m
from app import rules
from app.config import get_settings
from app.seed import load
from app.seed_data import read_seed
from app.timeutil import current_week, local_day, quarter_of, week_bounds_utc, week_window

API_DIR = Path(__file__).resolve().parents[1]
SUMMARY_KEYS = (
    "scorecard_week",
    "measurable_status",
    "issues_solved",
    "todos_created",
    "attendee_ids",
    "rating",
)


@contextmanager
def scratch_database() -> Iterator[str]:
    main_url = make_url(get_settings().database_url)
    name = f"report_{uuid.uuid4().hex[:12]}"
    admin = create_engine(main_url, isolation_level="AUTOCOMMIT")
    with admin.connect() as connection:
        connection.execute(text(f'CREATE DATABASE "{name}"'))
    try:
        yield main_url.set(database=name).render_as_string(hide_password=False)
    finally:
        with admin.connect() as connection:
            connection.execute(text(f'DROP DATABASE "{name}" WITH (FORCE)'))
        admin.dispose()


def migrate(url: str) -> None:
    config = Config(str(API_DIR / "alembic.ini"))
    config.set_main_option("sqlalchemy.url", url)
    command.upgrade(config, "head")


def _completion(todos: list[m.Todo], week: date, zone: ZoneInfo) -> dict[str, Any] | None:
    result = rules.completion(todos, week, week_bounds_utc(week, zone)[1])
    return None if result is None else asdict(result)


def build_report(session: Session, now: datetime) -> dict[str, Any]:
    zone = ZoneInfo(session.scalars(select(m.Company.timezone)).one())
    today = local_day(now, zone)
    this_week = current_week(now, zone)
    weeks = week_window(now, zone)
    scores = {(s.measurable_id, s.week_start): s.value for s in session.scalars(select(m.Score))}

    teams: dict[str, Any] = {}
    for team in sorted(session.scalars(select(m.Team)), key=lambda t: t.id):
        measurables = sorted(
            session.scalars(select(m.Measurable).where(m.Measurable.team_id == team.id)), key=lambda x: x.id
        )
        todos = list(session.scalars(select(m.Todo).where(m.Todo.team_id == team.id)))
        rocks = sorted(
            session.scalars(
                select(m.Rock).where(m.Rock.team_id == team.id, m.Rock.quarter == quarter_of(today))
            ),
            key=lambda r: r.id,
        )
        issues = session.scalars(select(m.Issue).where(m.Issue.team_id == team.id))
        meetings = sorted(
            session.scalars(
                select(m.Meeting).where(m.Meeting.team_id == team.id, m.Meeting.ended_at.is_not(None))
            ),
            key=lambda mt: mt.id,
        )

        rock_report = {}
        for rock in rocks:
            milestones = list(session.scalars(select(m.Milestone).where(m.Milestone.rock_id == rock.id)))
            rock_report[rock.id] = {
                "status": rules.rock_status(rock.seeded_status, milestones, today),
                "progress_percent": rules.rock_progress(rock.seeded_status, milestones),
            }

        teams[team.id] = {
            "measurable_status": {
                x.id: {
                    week.isoformat(): rules.measurable_status(
                        rules.goal_of(x), scores.get((x.id, week)), week, this_week
                    )
                    for week in weeks
                }
                for x in measurables
            },
            "todo_completion": {week.isoformat(): _completion(todos, week, zone) for week in weeks},
            "overdue_todos": rules.overdue(todos, today),
            "rocks": rock_report,
            "issue_order": rules.issue_order(issues),
            "meetings": {mt.id: {key: mt.summary[key] for key in SUMMARY_KEYS} for mt in meetings},
        }

    return {"now": now.astimezone(UTC).strftime("%Y-%m-%dT%H:%M:%SZ"), "teams": teams}


def main() -> None:
    parser = argparse.ArgumentParser(description="Print the rules report as JSON.")
    parser.add_argument(
        "--now", type=datetime.fromisoformat, help="the instant to report at (default: APP_NOW)"
    )
    args = parser.parse_args()
    now = args.now or get_settings().app_now
    if now.tzinfo is None:
        parser.error("--now needs a time zone, such as 2026-11-11T15:00:00Z")

    with scratch_database() as url:
        migrate(url)
        engine = create_engine(url)
        try:
            with Session(engine) as session:
                load(session, read_seed(get_settings().seed_path))
                report = build_report(session, now)
        finally:
            engine.dispose()

    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
