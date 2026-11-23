from datetime import UTC, date, datetime
from decimal import Decimal
from types import SimpleNamespace as Row

import pytest

from app.rules import (
    Completion,
    Goal,
    completion,
    half_up,
    issue_order,
    measurable_status,
    meeting_rating,
    overdue,
    rock_progress,
    rock_status,
)

CURRENT_WEEK = date(2026, 11, 9)
TODAY = date(2026, 11, 11)


def utc(*parts: int) -> datetime:
    return datetime(*parts, tzinfo=UTC)


def todo(id: str, due: date, done: datetime | None = None) -> Row:
    return Row(id=id, due_date=due, done_at=done)


def milestone(due: date, done: bool) -> Row:
    return Row(due_date=due, done=done)


@pytest.mark.parametrize(
    ("value", "places", "expected"),
    [("12.5", 0, "13"), ("8.25", 1, "8.3"), ("8.0", 1, "8.0"), ("89.5", 0, "90"), ("12.4", 0, "12")],
)
def test_half_up_rounds_halves_up(value, places, expected):
    assert half_up(Decimal(value), places) == Decimal(expected)


AT_LEAST_10 = Goal("at_least", value=Decimal(10))
AT_MOST_3 = Goal("at_most", value=Decimal("3.0"))
BETWEEN_2_AND_4 = Goal("between", min=Decimal(2), max=Decimal(4))
EXACTLY_1 = Goal("exactly", value=Decimal(1))


@pytest.mark.parametrize(
    ("goal", "score", "expected"),
    [
        (AT_LEAST_10, "10", "on_track"),
        (AT_LEAST_10, "9", "off_track"),
        (AT_MOST_3, "3.0", "on_track"),
        (AT_MOST_3, "3.1", "off_track"),
        (BETWEEN_2_AND_4, "2", "on_track"),
        (BETWEEN_2_AND_4, "4", "on_track"),
        (BETWEEN_2_AND_4, "1.8", "off_track"),
        (BETWEEN_2_AND_4, "4.5", "off_track"),
        (EXACTLY_1, "1", "on_track"),
        (EXACTLY_1, "0", "off_track"),
        (EXACTLY_1, "2", "off_track"),
    ],
)
def test_measurable_status_counts_the_goal_itself_as_on_track(goal, score, expected):
    assert measurable_status(goal, Decimal(score), date(2026, 11, 2), CURRENT_WEEK) == expected


def test_missing_score_is_off_track_in_a_closed_week_and_pending_in_the_current_week():
    assert measurable_status(AT_LEAST_10, None, date(2026, 10, 19), CURRENT_WEEK) == "off_track"
    assert measurable_status(AT_LEAST_10, None, CURRENT_WEEK, CURRENT_WEEK) == "pending"


def test_a_current_week_score_is_judged_normally():
    assert (
        measurable_status(Goal("at_least", value=Decimal(500)), Decimal(520), CURRENT_WEEK, CURRENT_WEEK)
        == "on_track"
    )


def test_completion_counts_t28_at_1159_pm_sunday_but_not_t29_at_1201_am_monday():
    week, week_end = date(2026, 11, 2), utc(2026, 11, 9, 6, 0)
    todos = [todo(f"t{n}", date(2026, 11, 4), utc(2026, 11, 4, 18, 0)) for n in range(8)]
    todos += [
        todo("t28", date(2026, 11, 6), utc(2026, 11, 9, 5, 59)),
        todo("t29", date(2026, 11, 8), utc(2026, 11, 9, 6, 1)),
    ]
    assert completion(todos, week, week_end) == Completion(due=10, done=9, rate_percent=90, meets_target=True)


def test_completion_in_the_169_hour_week_counts_t11():
    week, week_end = date(2026, 10, 26), utc(2026, 11, 2, 6, 0)
    todos = [
        todo("t10", date(2026, 10, 27), utc(2026, 10, 27, 20, 0)),
        todo("t11", date(2026, 10, 30), utc(2026, 11, 2, 5, 30)),
        todo("t13", date(2026, 10, 29)),
    ]
    assert completion(todos, week, week_end) == Completion(due=3, done=2, rate_percent=67, meets_target=False)


def test_completion_compares_the_exact_ratio_not_the_rounded_percent():
    week, week_end = date(2026, 11, 2), utc(2026, 11, 9, 6, 0)
    todos = [todo(f"d{n}", date(2026, 11, 3), utc(2026, 11, 3, 12, 0)) for n in range(179)]
    todos += [todo(f"n{n}", date(2026, 11, 3)) for n in range(21)]
    result = completion(todos, week, week_end)
    assert (result.rate_percent, result.meets_target) == (90, False)


def test_completion_is_none_when_nothing_is_due():
    assert completion([todo("t1", date(2026, 9, 1))], date(2026, 11, 2), utc(2026, 11, 9, 6, 0)) is None


def test_overdue_means_not_done_and_due_before_today():
    todos = [
        todo("t30", TODAY),
        todo("t12", date(2026, 11, 4)),
        todo("t31", date(2026, 11, 10)),
        todo("t5", date(2026, 11, 1), utc(2026, 11, 1, 12, 0)),
    ]
    assert overdue(todos, TODAY) == ["t12", "t31"]


def test_rock_with_a_milestone_due_today_stays_on_track():
    milestones = [
        milestone(date(2026, 10, 15), True),
        milestone(TODAY, False),
        milestone(date(2026, 12, 1), False),
    ]
    assert rock_status("on_track", milestones, TODAY) == "on_track"
    assert rock_progress("on_track", milestones) == 33


def test_rock_with_a_milestone_due_yesterday_turns_off_track():
    milestones = [milestone(date(2026, 10, 10), True), milestone(date(2026, 11, 10), False)]
    milestones += [milestone(date(2026, 12, day), False) for day in (1, 4, 8, 12, 15, 20)]
    assert rock_status("on_track", milestones, TODAY) == "off_track"
    assert rock_progress("on_track", milestones) == 13


def test_seeded_complete_wins_even_with_a_late_milestone():
    assert rock_status("complete", [milestone(date(2026, 11, 1), False)], TODAY) == "complete"


def test_rocks_without_milestones():
    assert rock_status("off_track", [], TODAY) == "off_track"
    assert rock_progress("complete", []) == 100
    assert rock_progress("on_track", []) == 0


def test_issue_order_puts_priority_first_then_oldest_and_no_priority_last():
    issues = [
        Row(id="i1", priority=5, created_at=utc(2026, 10, 20, 14, 0), solved_at=None),
        Row(id="i2", priority=5, created_at=utc(2026, 10, 14, 16, 0), solved_at=None),
        Row(id="i3", priority=3, created_at=utc(2026, 10, 5, 15, 0), solved_at=None),
        Row(id="i4", priority=None, created_at=utc(2026, 9, 1, 15, 0), solved_at=None),
        Row(id="i5", priority=4, created_at=utc(2026, 11, 9, 16, 0), solved_at=None),
        Row(id="i6", priority=2, created_at=utc(2026, 11, 3, 14, 0), solved_at=utc(2026, 11, 4, 15, 30)),
    ]
    assert issue_order(issues) == ["i2", "i1", "i5", "i3", "i4"]


def test_issue_order_breaks_a_full_tie_by_id():
    same = utc(2026, 11, 1, 12, 0)
    issues = [Row(id=id, priority=3, created_at=same, solved_at=None) for id in ("i9", "i10")]
    assert issue_order(issues) == ["i10", "i9"]


@pytest.mark.parametrize(
    ("ratings", "expected"),
    [([8, 9, 8, 8], Decimal("8.3")), ([8, 9, 7], Decimal("8.0")), ([], None)],
)
def test_meeting_rating_averages_to_one_decimal_half_up(ratings, expected):
    assert meeting_rating(ratings) == expected
