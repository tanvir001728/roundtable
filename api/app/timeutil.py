from datetime import UTC, date, datetime, time, timedelta
from zoneinfo import ZoneInfo


def local_day(instant: datetime, zone: ZoneInfo) -> date:
    return instant.astimezone(zone).date()


def week_start(day: date) -> date:
    return day - timedelta(days=day.weekday())


def week_bounds_utc(monday: date, zone: ZoneInfo) -> tuple[datetime, datetime]:
    start = datetime.combine(monday, time(0), tzinfo=zone)
    end = datetime.combine(monday + timedelta(days=7), time(0), tzinfo=zone)
    return start.astimezone(UTC), end.astimezone(UTC)


def current_week(now: datetime, zone: ZoneInfo) -> date:
    return week_start(local_day(now, zone))


def last_closed_week(now: datetime, zone: ZoneInfo) -> date:
    return current_week(now, zone) - timedelta(days=7)


def week_window(now: datetime, zone: ZoneInfo, weeks: int = 13) -> list[date]:
    current = current_week(now, zone)
    return [current - timedelta(days=7 * back) for back in range(weeks - 1, -1, -1)]


def quarter_of(day: date) -> str:
    return f"{day.year}-Q{(day.month - 1) // 3 + 1}"
