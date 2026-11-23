import threading
from concurrent.futures import ThreadPoolExecutor

from fastapi.testclient import TestClient
from sqlalchemy import func, select

from app import models as m
from app.main import app

PATH = "/api/teams/team_lead/measurables/{measurable}/weeks/{week}/issue"


def make_issue(client: TestClient, measurable: str, week: str):
    return client.post(PATH.format(measurable=measurable, week=week))


def test_a_cell_with_an_open_issue_returns_that_issue_with_200(sign_in):
    response = make_issue(sign_in("u2"), "m1", "2026-11-02")
    assert response.status_code == 200
    assert response.json()["id"] == "i5"


def test_a_cell_whose_issue_was_solved_gets_a_new_issue_with_201(sign_in):
    response = make_issue(sign_in("u3"), "m4", "2026-10-26")
    assert response.status_code == 201
    issue = response.json()
    assert issue["id"] == "i100"
    assert issue["title"] == "Payroll runs, week of Oct 26"
    assert issue["owner"] == {"id": "u3", "name": "Casey Cho"}
    assert issue["priority"] is None and issue["solved_at"] is None
    assert issue["source"] == {"measurable_id": "m4", "week_start": "2026-10-26"}
    assert issue["created_at"] == "2026-11-11T15:00:00Z"


def test_an_empty_cell_in_a_closed_week_is_off_track_so_it_qualifies(sign_in):
    response = make_issue(sign_in("u2"), "m5", "2026-10-19")
    assert response.status_code == 201
    assert response.json()["title"] == "Cash on hand, week of Oct 19"


def test_only_an_off_track_cell_can_become_an_issue(sign_in):
    client = sign_in("u2")
    on_track = make_issue(client, "m5", "2026-11-09")
    pending = make_issue(client, "m1", "2026-11-09")
    assert (on_track.status_code, on_track.json()["code"]) == (409, "not_off_track")
    assert (pending.status_code, pending.json()["code"]) == (409, "not_off_track")


def test_observers_and_other_teams_are_refused(sign_in):
    assert make_issue(sign_in("u5"), "m3", "2026-11-02").status_code == 403
    assert sign_in("u6").post(PATH.format(measurable="m3", week="2026-11-02")).status_code == 404


def test_ten_simultaneous_clicks_make_exactly_one_issue(sign_in, db):
    clients = []
    for _ in range(10):
        client = TestClient(app)
        assert client.post("/api/auth/login", json={"user_id": "u2"}).status_code == 204
        clients.append(client)
    start = threading.Barrier(10)

    def click(client: TestClient):
        start.wait()
        return make_issue(client, "m3", "2026-11-02")

    with ThreadPoolExecutor(max_workers=10) as pool:
        responses = list(pool.map(click, clients))

    statuses = sorted(response.status_code for response in responses)
    assert statuses == [200] * 9 + [201]
    assert len({response.json()["id"] for response in responses}) == 1
    open_for_cell = (
        select(func.count())
        .select_from(m.Issue)
        .where(m.Issue.source_measurable_id == "m3", m.Issue.solved_at.is_(None))
    )
    assert db.scalar(open_for_cell) == 1
