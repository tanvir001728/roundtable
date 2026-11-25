import pytest
from sqlalchemy.orm import Session

from app import models as m


@pytest.fixture
def other_company(db: Session) -> None:
    db.add(m.Company(id="co_2", name="Other Co", timezone="America/New_York"))
    db.flush()
    db.add(m.Team(id="team_other", company_id="co_2", name="Other Leadership"))
    db.add(
        m.User(id="u_other", company_id="co_2", name="Olive Other", email="olive@other.example", role="admin")
    )
    db.commit()


def test_an_admin_cannot_open_another_companys_team(sign_in, other_company):
    assert sign_in("u1").get("/api/teams/team_other").status_code == 404
    response = sign_in("u_other").get("/api/teams/team_lead")
    assert (response.status_code, response.json()["code"]) == (404, "team_not_found")


def test_an_admin_lists_only_their_own_companys_teams(sign_in, other_company):
    assert [t["id"] for t in sign_in("u_other").get("/api/me").json()["teams"]] == ["team_other"]
    assert "team_other" not in [t["id"] for t in sign_in("u1").get("/api/me").json()["teams"]]


def test_another_companys_admin_cannot_own_a_todo_here(sign_in, other_company):
    client = sign_in("u2")
    team = client.get("/api/teams/team_lead").json()
    assert "u_other" not in [u["id"] for u in team["eligible_owners"]]
    response = client.post(
        "/api/teams/team_lead/issues/i1/todos", json={"title": "Call the carrier", "owner_id": "u_other"}
    )
    assert (response.status_code, response.json()["code"]) == (422, "owner_not_eligible")
