import re

from app.main import app

SAMPLE = {
    "team_id": "team_lead",
    "measurable_id": "m1",
    "week_start": "2026-11-09",
    "issue_id": "i1",
    "todo_id": "t12",
    "meeting_id": "mt1",
}
WRITES = {"POST", "PUT", "PATCH", "DELETE"}
OPEN_TO_READERS = {("POST", "/api/teams/team_lead/meetings/mt1/join")}


def team_routes() -> list[tuple[str, str]]:
    routes = []
    for template, operations in app.openapi()["paths"].items():
        if template.startswith("/api/teams/{team_id}"):
            path = re.sub(r"\{(\w+)\}", lambda match: SAMPLE[match.group(1)], template)
            routes += [(method.upper(), path) for method in operations]
    return routes


def test_the_walk_covers_every_team_route():
    writes = [route for route in team_routes() if route[0] in WRITES]
    reads = [route for route in team_routes() if route[0] == "GET"]
    assert len(writes) == 14 and len(reads) == 8


def test_an_observer_is_refused_on_every_write_route(sign_in):
    client = sign_in("u5")
    for method, path in team_routes():
        if method in WRITES and (method, path) not in OPEN_TO_READERS:
            response = client.request(method, path, json={})
            assert (response.status_code, method, path) == (403, method, path)


def test_someone_outside_the_team_is_refused_on_every_team_route(sign_in):
    client = sign_in("u6")
    for method, path in team_routes():
        response = client.request(method, path, json={})
        assert (response.status_code, method, path) == (404, method, path)
