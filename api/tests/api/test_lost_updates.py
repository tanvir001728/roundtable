import threading
from concurrent.futures import ThreadPoolExecutor

from fastapi.testclient import TestClient

from app.main import app

SCORES = "/api/teams/team_lead/measurables/m1/scores"
ISSUES = "/api/teams/team_lead/issues"


def person(user_id: str) -> TestClient:
    client = TestClient(app)
    assert client.post("/api/auth/login", json={"user_id": user_id}).status_code == 204
    return client


def m1_cell(client: TestClient, week: str) -> dict:
    scorecard = client.get("/api/teams/team_lead/scorecard").json()
    row = next(x for x in scorecard["measurables"] if x["id"] == "m1")
    return next(c for c in row["cells"] if c["week"] == week)


def issue_version(client: TestClient, issue_id: str) -> int:
    return next(i["version"] for i in client.get(ISSUES).json() if i["id"] == issue_id)


def test_a_save_from_the_current_version_succeeds_and_moves_the_version(sign_in):
    blake = person("u2")
    seen = m1_cell(blake, "2026-11-02")["version"]
    response = blake.put(f"{SCORES}/2026-11-02", json={"value": "11", "version": seen})
    assert response.status_code == 200
    assert response.json()["value"] == "11"
    assert response.json()["version"] not in (None, seen)


def test_a_save_from_an_outdated_version_is_refused_and_says_who_changed_it(sign_in):
    casey, blake = person("u3"), person("u2")
    seen = m1_cell(blake, "2026-11-02")["version"]
    assert casey.put(f"{SCORES}/2026-11-02", json={"value": "9", "version": seen}).status_code == 200

    response = blake.put(f"{SCORES}/2026-11-02", json={"value": "7", "version": seen})
    assert response.status_code == 409
    assert response.json()["code"] == "edit_conflict"
    assert response.json()["detail"].startswith("Casey Cho changed this score to 9")
    assert m1_cell(blake, "2026-11-02")["value"] == "9"


def test_entering_a_score_someone_just_entered_is_refused(sign_in):
    casey, blake = person("u3"), person("u2")
    assert m1_cell(blake, "2026-11-09")["version"] is None
    assert casey.put(f"{SCORES}/2026-11-09", json={"value": "12", "version": None}).status_code == 200
    response = blake.put(f"{SCORES}/2026-11-09", json={"value": "10", "version": None})
    assert (response.status_code, response.json()["code"]) == (409, "edit_conflict")


def test_clearing_needs_the_current_version(sign_in):
    blake = person("u2")
    seen = m1_cell(blake, "2026-11-02")["version"]
    stale = blake.delete(f"{SCORES}/2026-11-02", params={"version": seen - 1})
    assert (stale.status_code, stale.json()["code"]) == (409, "edit_conflict")
    assert blake.delete(f"{SCORES}/2026-11-02", params={"version": seen}).status_code == 204
    assert m1_cell(blake, "2026-11-02")["value"] is None


def test_a_score_cleared_and_entered_again_never_reuses_an_old_version(sign_in):
    casey, blake = person("u3"), person("u2")
    seen = m1_cell(blake, "2026-11-02")["version"]
    assert casey.delete(f"{SCORES}/2026-11-02", params={"version": seen}).status_code == 204
    assert casey.put(f"{SCORES}/2026-11-02", json={"value": "8", "version": None}).status_code == 200
    assert blake.put(f"{SCORES}/2026-11-02", json={"value": "7", "version": seen}).status_code == 409


def test_ten_simultaneous_saves_from_one_version_let_exactly_one_through(sign_in):
    people = [person("u2" if i % 2 else "u3") for i in range(10)]
    seen = m1_cell(people[0], "2026-11-02")["version"]
    start = threading.Barrier(10)

    def save(pair: tuple[int, TestClient]) -> int:
        index, client = pair
        start.wait()
        return client.put(
            f"{SCORES}/2026-11-02", json={"value": str(20 + index), "version": seen}
        ).status_code

    with ThreadPoolExecutor(max_workers=10) as pool:
        statuses = sorted(pool.map(save, enumerate(people)))
    assert statuses == [200] + [409] * 9


def test_a_priority_change_from_an_outdated_version_is_refused(sign_in):
    casey, blake = person("u3"), person("u2")
    seen = issue_version(blake, "i4")
    changed = casey.patch(f"{ISSUES}/i4", json={"priority": 3, "version": seen})
    assert changed.status_code == 200 and changed.json()["version"] != seen

    response = blake.patch(f"{ISSUES}/i4", json={"priority": 5, "version": seen})
    assert (response.status_code, response.json()["code"]) == (409, "edit_conflict")
    assert response.json()["detail"].startswith("This Issue's priority was changed to P3")


def test_solving_an_issue_moves_its_version(sign_in):
    blake = person("u2")
    seen = issue_version(blake, "i4")
    solved = blake.post(f"{ISSUES}/i4/solve", json={"resolution_note": "Done."})
    assert solved.status_code == 200 and solved.json()["version"] != seen
