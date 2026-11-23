import re
from datetime import UTC, datetime, timedelta
from pathlib import Path

from app.clock import AnchoredClock, FixedClock

APP_NOW = datetime(2026, 11, 11, 15, 0, tzinfo=UTC)


def test_fixed_clock_never_moves():
    clock = FixedClock(APP_NOW)
    assert clock.now() == APP_NOW
    assert clock.now() == APP_NOW


def test_anchored_clock_starts_at_the_anchor_and_ticks():
    seconds = [100.0]
    clock = AnchoredClock(APP_NOW, monotonic=lambda: seconds[0])
    assert clock.now() == APP_NOW
    seconds[0] += 90
    assert clock.now() == APP_NOW + timedelta(seconds=90)


def test_no_code_reads_the_system_clock():
    app_dir = Path(__file__).resolve().parents[1] / "app"
    pattern = re.compile(r"datetime\.now\(|datetime\.utcnow\(|date\.today\(")
    offenders = [str(path) for path in app_dir.rglob("*.py") if pattern.search(path.read_text())]
    assert offenders == []
