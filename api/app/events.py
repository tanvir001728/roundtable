import asyncio
import json
import logging
from collections import defaultdict
from typing import Any

import psycopg
from sqlalchemy import text
from sqlalchemy.engine import make_url
from sqlalchemy.orm import Session

CHANNEL = "team_events"
logger = logging.getLogger(__name__)


def notify(db: Session, team_id: str, kind: str, **data: Any) -> None:
    payload = json.dumps({"team": team_id, "kind": kind} | data)
    db.execute(text("SELECT pg_notify(:channel, :payload)"), {"channel": CHANNEL, "payload": payload})


def sse_message(event: dict[str, Any]) -> str:
    data = event.get("meeting", {"team": event["team"], "kind": event["kind"]})
    return f"event: {event['kind']}\ndata: {json.dumps(data)}\n\n"


class Broker:
    def __init__(self) -> None:
        self._queues: dict[str, set[asyncio.Queue[dict[str, Any]]]] = defaultdict(set)

    def subscribe(self, team_id: str) -> asyncio.Queue[dict[str, Any]]:
        queue: asyncio.Queue[dict[str, Any]] = asyncio.Queue(maxsize=100)
        self._queues[team_id].add(queue)
        return queue

    def unsubscribe(self, team_id: str, queue: asyncio.Queue[dict[str, Any]]) -> None:
        self._queues[team_id].discard(queue)

    def publish(self, team_id: str, event: dict[str, Any]) -> None:
        for queue in list(self._queues.get(team_id, ())):
            if not queue.full():
                queue.put_nowait(event)


broker = Broker()


async def listen(database_url: str) -> None:
    conninfo = make_url(database_url).set(drivername="postgresql").render_as_string(hide_password=False)
    while True:
        try:
            async with await psycopg.AsyncConnection.connect(conninfo, autocommit=True) as connection:
                await connection.execute(f"LISTEN {CHANNEL}")
                async for notice in connection.notifies():
                    event = json.loads(notice.payload)
                    broker.publish(event["team"], event)
        except asyncio.CancelledError:
            raise
        except Exception:
            logger.warning("Event listener lost its database connection; reconnecting in 1 second")
            await asyncio.sleep(1)
