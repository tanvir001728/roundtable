def test_a_team_member_cannot_read_another_teams_data(sign_in):
    response = sign_in("u2").get("/api/teams/team_ops")
    assert response.status_code == 404
    assert response.json()["code"] == "team_not_found"


def test_a_guessed_team_id_looks_exactly_like_a_team_you_cannot_open(sign_in):
    client = sign_in("u2")
    hidden = client.get("/api/teams/team_ops")
    missing = client.get("/api/teams/team_nope")
    assert (hidden.status_code, hidden.json()) == (missing.status_code, missing.json())


def test_an_admin_opens_every_team_in_their_company(sign_in):
    client = sign_in("u1")
    for team in ("team_lead", "team_ops", "team_sales"):
        assert client.get(f"/api/teams/{team}").status_code == 200


def test_an_observer_opens_only_their_own_team(sign_in):
    client = sign_in("u5")
    assert client.get("/api/teams/team_lead").status_code == 200
    assert client.get("/api/teams/team_sales").status_code == 404


def test_team_routes_need_a_session(client):
    assert client.get("/api/teams/team_lead").status_code == 401


def test_team_detail_lists_members_and_the_eligible_owners(sign_in):
    team = sign_in("u2").get("/api/teams/team_sales").json()
    assert team["id"] == "team_sales" and team["name"] == "Sales"
    assert [(u["id"], u["role"]) for u in team["members"]] == [
        ("u2", "team_member"),
        ("u6", "team_member"),
        ("u7", "observer"),
    ]
    assert [u["id"] for u in team["eligible_owners"]] == ["u1", "u2", "u6"]
    assert team["can_write"] is True


def test_an_observer_sees_the_team_but_cannot_write(sign_in):
    assert sign_in("u5").get("/api/teams/team_lead").json()["can_write"] is False
