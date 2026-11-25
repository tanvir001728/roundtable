from sqlalchemy import select

from app import models as m


def cell(scorecard: dict, measurable_id: str, week: str) -> dict:
    row = next(x for x in scorecard["measurables"] if x["id"] == measurable_id)
    return next(c for c in row["cells"] if c["week"] == week)


def version(client, team: str, measurable_id: str, week: str) -> int | None:
    return cell(client.get(f"/api/teams/{team}/scorecard").json(), measurable_id, week)["version"]


def test_the_scorecard_shows_13_weeks_with_values_statuses_and_open_issues(sign_in):
    scorecard = sign_in("u2").get("/api/teams/team_lead/scorecard").json()
    assert scorecard["current_week"] == "2026-11-09"
    assert scorecard["weeks"][0] == "2026-08-17" and len(scorecard["weeks"]) == 13
    assert [x["id"] for x in scorecard["measurables"]] == ["m1", "m2", "m3", "m4", "m5"]
    m1 = scorecard["measurables"][0]
    assert m1["owner"] == {"id": "u2", "name": "Blake Brooks"}
    assert m1["goal"] == {"type": "at_least", "value": "10", "min": None, "max": None}
    seeded = cell(scorecard, "m1", "2026-11-02")
    assert isinstance(seeded.pop("version"), int)
    assert seeded == {
        "week": "2026-11-02",
        "value": "8",
        "status": "off_track",
        "open_issue_id": "i5",
    }
    assert cell(scorecard, "m1", "2026-11-09")["status"] == "pending"
    assert cell(scorecard, "m2", "2026-11-02")["value"] == "3.0"
    assert cell(scorecard, "m5", "2026-11-09")["status"] == "on_track"


def test_an_observer_reads_the_scorecard_but_cannot_edit_it(sign_in):
    client = sign_in("u5")
    assert client.get("/api/teams/team_lead/scorecard").status_code == 200
    response = client.put(
        "/api/teams/team_lead/measurables/m1/scores/2026-11-09", json={"value": "12", "version": None}
    )
    assert response.status_code == 403
    assert response.json()["code"] == "role_forbidden"


def test_another_teams_scorecard_is_not_found(sign_in):
    assert sign_in("u2").get("/api/teams/team_ops/scorecard").status_code == 404


def test_saving_a_score_returns_the_judged_cell_and_records_who_and_when(sign_in, db):
    response = sign_in("u2").put(
        "/api/teams/team_lead/measurables/m1/scores/2026-11-09", json={"value": "12", "version": None}
    )
    assert response.status_code == 200
    saved_cell = response.json()
    assert isinstance(saved_cell.pop("version"), int)
    assert saved_cell == {
        "week": "2026-11-09",
        "value": "12",
        "status": "on_track",
        "open_issue_id": None,
    }
    score = db.scalars(select(m.Score).where(m.Score.measurable_id == "m1")).all()
    saved = next(s for s in score if s.week_start.isoformat() == "2026-11-09")
    assert saved.updated_by == "u2" and saved.updated_at.isoformat() == "2026-11-11T15:00:00+00:00"


def test_each_save_starts_from_the_latest_version(sign_in):
    client = sign_in("u2")
    path = "/api/teams/team_lead/measurables/m1/scores/2026-11-02"
    first = client.put(
        path, json={"value": "11", "version": version(client, "team_lead", "m1", "2026-11-02")}
    )
    second = client.put(path, json={"value": "7", "version": first.json()["version"]})
    assert second.status_code == 200 and second.json()["version"] != first.json()["version"]
    scorecard = client.get("/api/teams/team_lead/scorecard").json()
    assert cell(scorecard, "m1", "2026-11-02")["value"] == "7"


def test_clearing_a_score_deletes_it(sign_in):
    client = sign_in("u2")
    seen = version(client, "team_lead", "m1", "2026-11-02")
    path = "/api/teams/team_lead/measurables/m1/scores/2026-11-02"
    assert client.delete(path, params={"version": seen}).status_code == 204
    cleared = cell(client.get("/api/teams/team_lead/scorecard").json(), "m1", "2026-11-02")
    assert cleared == {
        "week": "2026-11-02",
        "value": None,
        "status": "off_track",
        "open_issue_id": "i5",
        "version": None,
    }


def test_an_admin_edits_scores_in_any_team(sign_in):
    client = sign_in("u1")
    response = client.put(
        "/api/teams/team_sales/measurables/m6/scores/2026-11-02",
        json={"value": "55", "version": version(client, "team_sales", "m6", "2026-11-02")},
    )
    assert response.status_code == 200 and response.json()["status"] == "on_track"


def test_score_input_is_validated(sign_in):
    client = sign_in("u2")
    path = "/api/teams/team_lead/measurables/m1/scores"

    def code(week: str, body: dict) -> str:
        return client.put(f"{path}/{week}", json=body).json()["code"]

    assert code("2026-11-09", {"value": "abc", "version": None}) == "invalid_input"
    assert code("2026-11-09", {"value": "NaN", "version": None}) == "invalid_input"
    assert code("2026-11-09", {"value": "5"}) == "invalid_input"
    assert code("2026-11-10", {"value": "5", "version": None}) == "not_a_monday"
    assert code("2026-08-10", {"value": "5", "version": None}) == "week_out_of_range"


def test_a_measurable_from_another_team_is_not_found(sign_in):
    response = sign_in("u1").put(
        "/api/teams/team_lead/measurables/m6/scores/2026-11-09", json={"value": "5", "version": None}
    )
    assert response.status_code == 404
    assert response.json()["code"] == "measurable_not_found"
