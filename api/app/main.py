from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI

from app import errors
from app.clock import get_clock
from app.routers import auth, health, issues, rocks, scorecard, teams, todos


@asynccontextmanager
async def start_clock(app: FastAPI) -> AsyncIterator[None]:
    get_clock()
    yield


app = FastAPI(
    title="Roundtable API",
    version="0.1.0",
    docs_url="/api/docs",
    redoc_url=None,
    openapi_url="/api/openapi.json",
    lifespan=start_clock,
)
errors.install(app)

app.include_router(health.router)
app.include_router(auth.router)
app.include_router(teams.router)
app.include_router(scorecard.router)
app.include_router(issues.router)
app.include_router(todos.router)
app.include_router(rocks.router)
