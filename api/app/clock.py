import time
from collections.abc import Callable
from datetime import datetime, timedelta
from functools import lru_cache
from typing import Annotated, Protocol

from fastapi import Depends

from app.config import get_settings


class Clock(Protocol):
    def now(self) -> datetime: ...


class FixedClock:
    def __init__(self, at: datetime) -> None:
        self.at = at

    def now(self) -> datetime:
        return self.at


class AnchoredClock:
    def __init__(self, anchor: datetime, monotonic: Callable[[], float] = time.monotonic) -> None:
        self._anchor = anchor
        self._monotonic = monotonic
        self._started = monotonic()

    def now(self) -> datetime:
        return self._anchor + timedelta(seconds=self._monotonic() - self._started)


@lru_cache
def get_clock() -> Clock:
    return AnchoredClock(get_settings().app_now)


ClockDep = Annotated[Clock, Depends(get_clock)]
