from datetime import UTC, datetime
from pathlib import Path
from types import SimpleNamespace as Row
from zoneinfo import ZoneInfo

from app import models as m
from app.rules import meeting_summary
from app.seed_data import read_seed, rows_from_seed

SEED = Path(__file__).resolve().parents[2] / "seed" / "seed.json"
ATTENDEES = ["u1", "u2", "u3", "u4", "u5"]


def seeded_summaries() -> dict[str, dict]:
    meetings = rows_from_seed(read_seed(str(SEED)))[m.Meeting]
    return {row["id"]: row["summary"] for row in meetings}


def test_mt1_matches_the_answer_key():
    assert seeded_summaries()["mt1"] == {
        "schema_version": 1,
        "scorecard_week": "2026-10-19",
        "measurable_status": {
            "m1": "on_track",
            "m2": "on_track",
            "m3": "on_track",
            "m4": "on_track",
            "m5": "off_track",
        },
        "issues_solved": ["i7"],
        "todos_created": ["t20"],
        "attendee_ids": ATTENDEES,
        "rating": 8.0,
    }


def test_mt2_matches_the_answer_key():
    assert seeded_summaries()["mt2"] == {
        "schema_version": 1,
        "scorecard_week": "2026-10-26",
        "measurable_status": {
            "m1": "off_track",
            "m2": "on_track",
            "m3": "on_track",
            "m4": "off_track",
            "m5": "on_track",
        },
        "issues_solved": ["i6"],
        "todos_created": ["t30"],
        "attendee_ids": ATTENDEES,
        "rating": 8.3,
    }


def test_the_window_includes_both_ends():
    start, end = datetime(2026, 11, 4, 15, 0, tzinfo=UTC), datetime(2026, 11, 4, 16, 0, tzinfo=UTC)
    issues = [
        Row(id="i1", priority=None, created_at=start, solved_at=start),
        Row(id="i2", priority=None, created_at=start, solved_at=end),
        Row(id="i3", priority=None, created_at=start, solved_at=datetime(2026, 11, 4, 16, 1, tzinfo=UTC)),
    ]
    summary = meeting_summary(start, end, ZoneInfo("America/Chicago"), [], {}, issues, [], [], [])
    assert summary["issues_solved"] == ["i1", "i2"]
