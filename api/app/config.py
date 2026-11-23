from datetime import datetime
from functools import lru_cache

from pydantic import field_validator
from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    database_url: str
    app_now: datetime = datetime.fromisoformat("2026-11-11T15:00:00Z")
    session_secret: str
    seed_path: str = "../seed/seed.json"

    @field_validator("app_now")
    @classmethod
    def must_have_time_zone(cls, value: datetime) -> datetime:
        if value.tzinfo is None:
            raise ValueError("APP_NOW needs a time zone, such as 2026-11-11T15:00:00Z")
        return value


@lru_cache
def get_settings() -> Settings:
    return Settings()
