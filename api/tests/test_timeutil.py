from datetime import UTC, date, datetime, timedelta
from itertools import pairwise
from zoneinfo import ZoneInfo

from app.timeutil import (
    current_week,
    last_closed_week,
    local_day,
    quarter_of,
    week_bounds_utc,
    week_start,
    week_window,
)

CHICAGO = ZoneInfo("America/Chicago")
APP_NOW = datetime(2026, 11, 11, 15, 0, tzinfo=UTC)


def utc(*parts: int) -> datetime:
    return datetime(*parts, tzinfo=UTC)


def test_local_day_uses_chicago_not_utc():
    assert local_day(APP_NOW, CHICAGO) == date(2026, 11, 11)
    assert local_day(utc(2026, 11, 11, 3, 0), CHICAGO) == date(2026, 11, 10)


def test_today_does_not_flip_at_utc_midnight():
    assert local_day(utc(2026, 11, 12, 1, 59), CHICAGO) == date(2026, 11, 11)


def test_week_start_is_the_monday():
    assert week_start(date(2026, 11, 11)) == date(2026, 11, 9)
    assert week_start(date(2026, 11, 9)) == date(2026, 11, 9)
    assert week_start(date(2026, 11, 8)) == date(2026, 11, 2)


def test_normal_week_is_168_hours():
    start, end = week_bounds_utc(date(2026, 11, 2), CHICAGO)
    assert (start, end) == (utc(2026, 11, 2, 6, 0), utc(2026, 11, 9, 6, 0))
    assert end - start == timedelta(hours=168)


def test_dst_week_is_169_hours():
    start, end = week_bounds_utc(date(2026, 10, 26), CHICAGO)
    assert (start, end) == (utc(2026, 10, 26, 5, 0), utc(2026, 11, 2, 6, 0))
    assert end - start == timedelta(hours=169)


def test_t11_done_late_sunday_counts_in_the_dst_week():
    start, end = week_bounds_utc(date(2026, 10, 26), CHICAGO)
    assert start <= utc(2026, 11, 2, 5, 30) < end


def test_midnight_boundary_t28_counts_t29_does_not():
    _, end = week_bounds_utc(date(2026, 11, 2), CHICAGO)
    assert utc(2026, 11, 9, 5, 59) < end
    assert not utc(2026, 11, 9, 6, 1) < end


def test_current_and_last_closed_week():
    assert current_week(APP_NOW, CHICAGO) == date(2026, 11, 9)
    assert last_closed_week(APP_NOW, CHICAGO) == date(2026, 11, 2)


def test_window_is_13_mondays_ending_with_the_current_week():
    weeks = week_window(APP_NOW, CHICAGO)
    assert len(weeks) == 13
    assert weeks[0] == date(2026, 8, 17)
    assert weeks[-1] == date(2026, 11, 9)
    assert all(later - earlier == timedelta(days=7) for earlier, later in pairwise(weeks))


def test_quarter_follows_the_chicago_date():
    assert quarter_of(date(2026, 11, 11)) == "2026-Q4"
    assert quarter_of(date(2027, 1, 1)) == "2027-Q1"
    assert quarter_of(local_day(utc(2027, 1, 1, 4, 59), CHICAGO)) == "2026-Q4"
