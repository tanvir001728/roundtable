import asyncio
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager, suppress

from fastapi import FastAPI

from app import errors, events
from app.clock import get_clock
from app.config import get_settings
from app.routers import auth, health, issues, meetings, rocks, scorecard, teams, todos
from app.routers import events as event_stream


@asynccontextmanager
async def startup(app: FastAPI) -> AsyncIterator[None]:
    get_clock()
    listener = asyncio.create_task(events.listen(get_settings().database_url))
    yield
    listener.cancel()
    with suppress(asyncio.CancelledError):
        await listener


app = FastAPI(
    title="Roundtable API",
    version="0.1.0",
    docs_url="/api/docs",
    redoc_url=None,
    openapi_url="/api/openapi.json",
    lifespan=startup,
)
errors.install(app)

for router in (health, auth, teams, scorecard, issues, todos, rocks, meetings, event_stream):
    app.include_router(router.router)
