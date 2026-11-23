from collections.abc import Iterator
from datetime import UTC, datetime

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, text
from sqlalchemy.engine import make_url
from sqlalchemy.orm import Session

from app.clock import FixedClock, get_clock
from app.config import get_settings
from app.db import SessionLocal
from app.main import app
from app.report import migrate
from app.seed import load, reset
from app.seed_data import read_seed

APP_NOW = datetime(2026, 11, 11, 15, 0, tzinfo=UTC)


@pytest.fixture(scope="session")
def database() -> Iterator[None]:
    url = make_url(get_settings().database_url)
    admin = create_engine(url.set(database="postgres"), isolation_level="AUTOCOMMIT")
    with admin.connect() as connection:
        connection.execute(text(f'DROP DATABASE IF EXISTS "{url.database}" WITH (FORCE)'))
        connection.execute(text(f'CREATE DATABASE "{url.database}"'))
    admin.dispose()
    migrate(url.render_as_string(hide_password=False))
    yield


@pytest.fixture
def db(database: None) -> Iterator[Session]:
    with SessionLocal() as session:
        reset(session)
        load(session, read_seed(get_settings().seed_path))
        yield session


@pytest.fixture
def clock() -> FixedClock:
    return FixedClock(APP_NOW)


@pytest.fixture
def client(db: Session, clock: FixedClock) -> Iterator[TestClient]:
    app.dependency_overrides[get_clock] = lambda: clock
    with TestClient(app) as test_client:
        yield test_client
    app.dependency_overrides.clear()


@pytest.fixture
def sign_in(client: TestClient):
    def as_user(user_id: str) -> TestClient:
        response = client.post("/api/auth/login", json={"user_id": user_id})
        assert response.status_code == 204
        return client

    return as_user
