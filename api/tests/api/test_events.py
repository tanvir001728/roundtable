import asyncio
import json

import psycopg
import pytest
from sqlalchemy.engine import make_url

from app.config import get_settings
from app.events import Broker, sse_message


def listen_connection() -> psycopg.Connection:
    url = make_url(get_settings().database_url).set(drivername="postgresql")
    connection = psycopg.connect(url.render_as_string(hide_password=False), autocommit=True)
    connection.execute("LISTEN team_events")
    return connection


@pytest.mark.anyio
async def test_the_broker_delivers_a_teams_events_only_to_that_teams_streams():
    broker = Broker()
    lead_a, lead_b, sales = (
        broker.subscribe("team_lead"),
        broker.subscribe("team_lead"),
        broker.subscribe("team_sales"),
    )
    broker.publish("team_lead", {"team": "team_lead", "kind": "issues"})
    assert (await lead_a.get())["kind"] == (await lead_b.get())["kind"] == "issues"
    assert sales.empty()
    broker.unsubscribe("team_lead", lead_a)
    broker.publish("team_lead", {"team": "team_lead", "kind": "todos"})
    assert lead_a.empty() and not lead_b.empty()
    await asyncio.sleep(0)


def test_an_event_is_one_sse_message():
    message = sse_message({"team": "team_lead", "kind": "scores"})
    assert message == 'event: scores\ndata: {"team": "team_lead", "kind": "scores"}\n\n'
    meeting = sse_message({"team": "team_lead", "kind": "meeting", "meeting": {"id": "mt100"}})
    assert meeting == 'event: meeting\ndata: {"id": "mt100"}\n\n'


def test_a_committed_write_notifies_and_a_refused_write_does_not(sign_in):
    with listen_connection() as connection:
        refused = sign_in("u5").put(
            "/api/teams/team_lead/measurables/m1/scores/2026-11-09", json={"value": "3", "version": None}
        )
        assert refused.status_code == 403
        assert list(connection.notifies(timeout=0.5)) == []

        sign_in("u2").put(
            "/api/teams/team_lead/measurables/m1/scores/2026-11-09", json={"value": "12", "version": None}
        )
        events = [json.loads(n.payload) for n in connection.notifies(timeout=2, stop_after=1)]
        assert events == [{"team": "team_lead", "kind": "scores"}]


def test_meeting_events_carry_the_full_meeting_state(sign_in):
    with listen_connection() as connection:
        sign_in("u3").post("/api/teams/team_lead/meetings")
        event = json.loads(next(iter(connection.notifies(timeout=2, stop_after=1))).payload)
        assert event["kind"] == "meeting"
        assert event["meeting"]["section"] == "scorecard" and event["meeting"]["attendees"][0]["id"] == "u3"
