import asyncio
from collections.abc import AsyncIterator
from typing import Annotated

from fastapi import APIRouter, Cookie
from fastapi.concurrency import run_in_threadpool
from fastapi.responses import StreamingResponse

from app.access import require
from app.auth import current_user
from app.db import SessionLocal
from app.events import broker, sse_message

router = APIRouter(prefix="/api/teams/{team_id}", tags=["events"])
HEARTBEAT_SECONDS = 15


def _check_read(team_id: str, session_token: str | None) -> None:
    with SessionLocal() as db:
        require("read")(team_id, current_user(db, session_token), db)


@router.get("/events", response_class=StreamingResponse)
async def team_events(
    team_id: str, roundtable_session: Annotated[str | None, Cookie()] = None
) -> StreamingResponse:
    await run_in_threadpool(_check_read, team_id, roundtable_session)
    queue = broker.subscribe(team_id)

    async def stream() -> AsyncIterator[str]:
        try:
            yield ": connected\n\n"
            while True:
                try:
                    event = await asyncio.wait_for(queue.get(), timeout=HEARTBEAT_SECONDS)
                except TimeoutError:
                    yield ": heartbeat\n\n"
                    continue
                yield sse_message(event)
        finally:
            broker.unsubscribe(team_id, queue)

    return StreamingResponse(stream(), media_type="text/event-stream", headers={"Cache-Control": "no-cache"})
