from datetime import UTC, datetime, timedelta

from sqlalchemy import text, update
from sqlalchemy.orm import Session

from app import models as m
from app.clock import instant_columns, start_time

APP_NOW = datetime(2026, 11, 11, 15, 0, tzinfo=UTC)


def test_a_fresh_database_starts_the_clock_at_app_now(db: Session):
    assert start_time(db, APP_NOW) == APP_NOW


def test_a_restart_continues_from_the_newest_recorded_time(db: Session):
    later = APP_NOW + timedelta(hours=11, minutes=45)
    db.execute(update(m.Issue).where(m.Issue.id == "i1").values(solved_at=later, resolution_note="Hired."))
    assert start_time(db, APP_NOW) == later


def test_a_newer_app_now_wins_over_older_records(db: Session):
    next_week = APP_NOW + timedelta(days=7)
    assert start_time(db, next_week) == next_week


def test_every_timestamp_column_in_the_schema_is_checked(db: Session):
    in_schema = {
        f"{table}.{column}"
        for table, column in db.execute(
            text(
                "SELECT table_name, column_name FROM information_schema.columns "
                "WHERE table_schema = 'public' AND data_type = 'timestamp with time zone'"
            )
        )
    }
    assert {f"{c.table.name}.{c.name}" for c in instant_columns()} == in_schema
