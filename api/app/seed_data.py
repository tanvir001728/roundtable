"""Turns seed.json into typed rows, one list per table, without touching the database."""

import json
from datetime import date, datetime
from decimal import Decimal
from pathlib import Path
from types import SimpleNamespace
from typing import Any
from zoneinfo import ZoneInfo

from app import models as m
from app.rules import MeetingSummary, meeting_summary

Row = dict[str, Any]


def _ts(value: str | None) -> datetime | None:
    return datetime.fromisoformat(value) if value else None


def _day(value: str | None) -> date | None:
    return date.fromisoformat(value) if value else None


def _goal(goal: Row) -> Row:
    if goal["type"] == "between":
        return {"goal_type": "between", "goal_value": None, "goal_min": goal["min"], "goal_max": goal["max"]}
    return {"goal_type": goal["type"], "goal_value": goal["value"], "goal_min": None, "goal_max": None}


def _summary(
    meeting: Row,
    zone: ZoneInfo,
    measurables: list[Row],
    scores: list[Row],
    issues: list[Row],
    todos: list[Row],
) -> MeetingSummary | None:
    if meeting["ended_at"] is None:
        return None
    team_id = meeting["team_id"]
    return meeting_summary(
        started_at=_ts(meeting["started_at"]),
        ended_at=_ts(meeting["ended_at"]),
        zone=zone,
        measurables=[SimpleNamespace(**x) for x in measurables if x["team_id"] == team_id],
        scores={(s["measurable_id"], s["week_start"]): s["value"] for s in scores},
        issues=[SimpleNamespace(**x) for x in issues if x["team_id"] == team_id],
        todos=[SimpleNamespace(**x) for x in todos if x["team_id"] == team_id],
        attendee_ids=meeting["attendee_ids"],
        ratings=[r["rating"] for r in meeting["ratings"]],
    )


def rows_from_seed(seed: Row) -> dict[type[m.Base], list[Row]]:
    """Rows per table, in foreign-key order."""
    company = seed["company"]
    zone = ZoneInfo(company["timezone"])
    measurables = [
        {
            "id": x["id"],
            "team_id": x["team_id"],
            "name": x["name"],
            "owner_id": x["owner_id"],
            "unit": x["unit"],
        }
        | _goal(x["goal"])
        for x in seed["measurables"]
    ]
    scores = [
        {"measurable_id": s["measurable_id"], "week_start": _day(s["week_start"]), "value": s["value"]}
        for s in seed["scores"]
    ]
    issues = [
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
    ]
    todos = [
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
    ]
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
        m.Measurable: measurables,
        m.Score: scores,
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
        m.Issue: issues,
        m.Todo: todos,
        m.Meeting: [
            {
                "id": x["id"],
                "team_id": x["team_id"],
                "facilitator_id": x["facilitator_id"],
                "started_at": _ts(x["started_at"]),
                "ended_at": _ts(x["ended_at"]),
                "summary": _summary(x, zone, measurables, scores, issues, todos),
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


def read_seed(path: str) -> Row:
    # Decimal, not float, so scores compare exactly.
    return json.loads(Path(path).read_text(), parse_float=Decimal)
