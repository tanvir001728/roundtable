"""Business rules as pure functions: no database and no clock inside."""

from collections.abc import Iterable, Mapping, Sequence
from dataclasses import dataclass
from datetime import date, datetime, timedelta
from decimal import ROUND_HALF_UP, Decimal
from typing import Literal, Protocol, TypedDict
from zoneinfo import ZoneInfo

from app.timeutil import current_week, last_closed_week

Status = Literal["on_track", "off_track", "pending"]
RockStatus = Literal["on_track", "off_track", "complete"]


class TodoLike(Protocol):
    id: str
    due_date: date
    done_at: datetime | None


class MilestoneLike(Protocol):
    due_date: date
    done: bool


class IssueLike(Protocol):
    id: str
    priority: int | None
    created_at: datetime
    solved_at: datetime | None


class MeasurableLike(Protocol):
    id: str
    goal_type: str
    goal_value: Decimal | None
    goal_min: Decimal | None
    goal_max: Decimal | None


class CreatedLike(Protocol):
    id: str
    created_at: datetime


class MeetingSummary(TypedDict):
    schema_version: int
    scorecard_week: str
    measurable_status: dict[str, Status]
    issues_solved: list[str]
    todos_created: list[str]
    attendee_ids: list[str]
    rating: float | None


@dataclass(frozen=True)
class Goal:
    type: str
    value: Decimal | None = None
    min: Decimal | None = None
    max: Decimal | None = None


@dataclass(frozen=True)
class Completion:
    due: int
    done: int
    rate_percent: int
    meets_target: bool


def half_up(value: Decimal, places: int = 0) -> Decimal:
    return value.quantize(Decimal(1).scaleb(-places), rounding=ROUND_HALF_UP)


def measurable_status(goal: Goal, score: Decimal | None, week: date, current_week: date) -> Status:
    if score is None:
        return "pending" if week == current_week else "off_track"
    match goal.type:
        case "at_least":
            on_track = score >= goal.value
        case "at_most":
            on_track = score <= goal.value
        case "between":
            on_track = goal.min <= score <= goal.max
        case "exactly":
            on_track = score == goal.value
        case _:
            raise ValueError(f"unknown goal type {goal.type!r}")
    return "on_track" if on_track else "off_track"


def completion(todos: Iterable[TodoLike], week: date, week_end_utc: datetime) -> Completion | None:
    due = [t for t in todos if week <= t.due_date < week + timedelta(days=7)]
    if not due:
        return None
    done = sum(1 for t in due if t.done_at is not None and t.done_at < week_end_utc)
    return Completion(
        due=len(due),
        done=done,
        rate_percent=int(half_up(Decimal(done) * 100 / len(due))),
        meets_target=done * 10 >= len(due) * 9,
    )


def overdue(todos: Iterable[TodoLike], today: date) -> list[str]:
    return sorted(t.id for t in todos if t.done_at is None and t.due_date < today)


def rock_status(seeded_status: str, milestones: Iterable[MilestoneLike], today: date) -> RockStatus:
    if seeded_status == "complete":
        return "complete"
    late = any(not m.done and m.due_date < today for m in milestones)
    return "off_track" if seeded_status == "off_track" or late else "on_track"


def rock_progress(seeded_status: str, milestones: Sequence[MilestoneLike]) -> int:
    if not milestones:
        return 100 if seeded_status == "complete" else 0
    done = sum(1 for m in milestones if m.done)
    return int(half_up(Decimal(done) * 100 / len(milestones)))


def issue_order(issues: Iterable[IssueLike]) -> list[str]:
    unsolved = [i for i in issues if i.solved_at is None]
    unsolved.sort(key=lambda i: (i.priority is None, -(i.priority or 0), i.created_at, i.id))
    return [i.id for i in unsolved]


def meeting_rating(ratings: Iterable[int]) -> Decimal | None:
    values = list(ratings)
    if not values:
        return None
    return half_up(Decimal(sum(values)) / len(values), 1)


def goal_of(measurable: MeasurableLike) -> Goal:
    return Goal(measurable.goal_type, measurable.goal_value, measurable.goal_min, measurable.goal_max)


def meeting_summary(
    started_at: datetime,
    ended_at: datetime,
    zone: ZoneInfo,
    measurables: Iterable[MeasurableLike],
    scores: Mapping[tuple[str, date], Decimal],
    issues: Iterable[IssueLike],
    todos: Iterable[CreatedLike],
    attendee_ids: Iterable[str],
    ratings: Iterable[int],
) -> MeetingSummary:
    week = last_closed_week(started_at, zone)
    rating = meeting_rating(ratings)
    return {
        "schema_version": 1,
        "scorecard_week": week.isoformat(),
        "measurable_status": {
            measurable.id: measurable_status(
                goal_of(measurable), scores.get((measurable.id, week)), week, current_week(started_at, zone)
            )
            for measurable in sorted(measurables, key=lambda measurable: measurable.id)
        },
        "issues_solved": sorted(
            i.id for i in issues if i.solved_at is not None and started_at <= i.solved_at <= ended_at
        ),
        "todos_created": sorted(t.id for t in todos if started_at <= t.created_at <= ended_at),
        "attendee_ids": sorted(attendee_ids),
        "rating": None if rating is None else float(rating),
    }
