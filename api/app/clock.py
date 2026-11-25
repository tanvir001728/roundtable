import time
from collections.abc import Callable
from datetime import datetime, timedelta
from functools import lru_cache
from typing import Annotated, Protocol

from fastapi import Depends
from sqlalchemy import Column, DateTime, func, select
from sqlalchemy.orm import Session

from app.config import get_settings
from app.db import SessionLocal
from app.models import Base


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


def instant_columns() -> list[Column]:
    return [c for table in Base.metadata.sorted_tables for c in table.columns if isinstance(c.type, DateTime)]


# A restart resumes from the newest recorded time, so new writes never land before earlier ones.
def start_time(db: Session, app_now: datetime) -> datetime:
    newest_per_column = (select(func.max(column)).scalar_subquery() for column in instant_columns())
    newest = db.scalar(select(func.greatest(*newest_per_column)))
    return max(app_now, newest) if newest else app_now


@lru_cache
def get_clock() -> Clock:
    with SessionLocal() as db:
        return AnchoredClock(start_time(db, get_settings().app_now))


ClockDep = Annotated[Clock, Depends(get_clock)]
