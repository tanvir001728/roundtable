"""Load seed.json. Safe to rerun: rows that already exist are left untouched."""

import argparse
import json
from datetime import date, datetime
from decimal import Decimal
from pathlib import Path
from typing import Any

from sqlalchemy import select, text
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.orm import Session

from app import models as m
from app.config import get_settings
from app.db import SessionLocal

Row = dict[str, Any]


def _ts(value: str | None) -> datetime | None:
    return datetime.fromisoformat(value) if value else None


def _day(value: str | None) -> date | None:
    return date.fromisoformat(value) if value else None


def _goal(goal: Row) -> Row:
    if goal["type"] == "between":
        return {"goal_type": "between", "goal_value": None, "goal_min": goal["min"], "goal_max": goal["max"]}
    return {"goal_type": goal["type"], "goal_value": goal["value"], "goal_min": None, "goal_max": None}


def rows_from_seed(seed: Row) -> dict[type[m.Base], list[Row]]:
    """Rows per table, in foreign-key order."""
    company = seed["company"]
    return {
        m.Company: [{"id": company["id"], "name": company["name"], "timezone": company["timezone"]}],
        m.Team: [{"id": t["id"], "company_id": company["id"], "name": t["name"]} for t in seed["teams"]],
        m.User: [
            {
                "id": u["id"],
                "company_id": company["id"],
                "name": u["name"],
                "email": u["email"],
                "role": u["role"],
            }
            for u in seed["users"]
        ],
        m.Membership: [{"user_id": x["user_id"], "team_id": x["team_id"]} for x in seed["memberships"]],
        m.Measurable: [
            {
                "id": x["id"],
                "team_id": x["team_id"],
                "name": x["name"],
                "owner_id": x["owner_id"],
                "unit": x["unit"],
            }
            | _goal(x["goal"])
            for x in seed["measurables"]
        ],
        m.Score: [
            {"measurable_id": s["measurable_id"], "week_start": _day(s["week_start"]), "value": s["value"]}
            for s in seed["scores"]
        ],
        m.Rock: [
            {
                "id": r["id"],
                "team_id": r["team_id"],
                "title": r["title"],
                "owner_id": r["owner_id"],
                "quarter": r["quarter"],
                "seeded_status": r["status"],
            }
            for r in seed["rocks"]
        ],
        m.Milestone: [
            {
                "id": x["id"],
                "rock_id": x["rock_id"],
                "title": x["title"],
                "due_date": _day(x["due_date"]),
                "done": x["done"],
            }
            for x in seed["milestones"]
        ],
        m.Issue: [
            {
                "id": i["id"],
                "team_id": i["team_id"],
                "title": i["title"],
                "owner_id": i["owner_id"],
                "priority": i["priority"],
                "created_at": _ts(i["created_at"]),
                "solved_at": _ts(i["solved_at"]),
                "resolution_note": i["resolution_note"],
                "source_measurable_id": (i["source"] or {}).get("measurable_id"),
                "source_week_start": _day((i["source"] or {}).get("week_start")),
            }
            for i in seed["issues"]
        ],
        m.Todo: [
            {
                "id": t["id"],
                "team_id": t["team_id"],
                "title": t["title"],
                "owner_id": t["owner_id"],
                "due_date": _day(t["due_date"]),
                "created_at": _ts(t["created_at"]),
                "done_at": _ts(t["done_at"]),
                "source_issue_id": t["source_issue_id"],
            }
            for t in seed["todos"]
        ],
        m.Meeting: [
            {
                "id": x["id"],
                "team_id": x["team_id"],
                "facilitator_id": x["facilitator_id"],
                "started_at": _ts(x["started_at"]),
                "ended_at": _ts(x["ended_at"]),
            }
            for x in seed["meetings"]
        ],
        m.MeetingAttendee: [
            {"meeting_id": x["id"], "user_id": user_id, "joined_at": _ts(x["started_at"])}
            for x in seed["meetings"]
            for user_id in x["attendee_ids"]
        ],
        m.MeetingRating: [
            {"meeting_id": x["id"], "user_id": r["user_id"], "rating": r["rating"]}
            for x in seed["meetings"]
            for r in x["ratings"]
        ],
    }


def load(session: Session, seed: Row) -> dict[str, int]:
    added: dict[str, int] = {}
    for model, rows in rows_from_seed(seed).items():
        if rows:
            stmt = insert(model).values(rows).on_conflict_do_nothing()
            inserted = session.execute(stmt.returning(*model.__table__.primary_key.columns)).all()
            added[model.__tablename__] = len(inserted)
    session.commit()
    return added


def reset(session: Session) -> None:
    tables = ", ".join(table.name for table in reversed(m.Base.metadata.sorted_tables))
    session.execute(text(f"TRUNCATE {tables} CASCADE"))
    sequences = session.scalars(
        text("SELECT sequencename FROM pg_sequences WHERE schemaname = current_schema()")
    ).all()
    for seq in sequences:
        session.execute(text(f"ALTER SEQUENCE {seq} RESTART"))


def read_seed(path: str) -> Row:
    # Decimal, not float, so scores compare exactly.
    return json.loads(Path(path).read_text(), parse_float=Decimal)


def main() -> None:
    parser = argparse.ArgumentParser(description="Load seed.json into the database.")
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--reset", action="store_true", help="empty every table before loading")
    mode.add_argument("--if-empty", action="store_true", help="do nothing if the database already has data")
    args = parser.parse_args()

    seed = read_seed(get_settings().seed_path)
    with SessionLocal() as session:
        if args.if_empty and session.scalar(select(m.Company.id).limit(1)) is not None:
            print("seed: the database already has data, nothing loaded")
            return
        if args.reset:
            reset(session)
        added = load(session, seed)

    total = sum(added.values())
    detail = ", ".join(f"{table} {count}" for table, count in added.items() if count)
    print(f"seed: added {total} rows" + (f" ({detail})" if detail else ", everything was already there"))


if __name__ == "__main__":
    main()
