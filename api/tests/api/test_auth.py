def test_the_picker_lists_every_seeded_user(client):
    response = client.get("/api/users")
    assert response.status_code == 200
    users = response.json()
    assert len(users) == 9
    assert users[0] == {"id": "u1", "name": "Avery Admin", "role": "admin"}


def test_sign_in_sets_a_protected_cookie_and_me_returns_the_user(client):
    response = client.post("/api/auth/login", json={"user_id": "u2"})
    assert response.status_code == 204
    cookie = response.headers["set-cookie"].lower()
    assert "httponly" in cookie and "samesite=lax" in cookie and "path=/" in cookie
    me = client.get("/api/me").json()
    assert me["id"] == "u2" and me["role"] == "team_member"
    assert [team["id"] for team in me["teams"]] == ["team_lead", "team_sales"]


def test_me_without_a_session_is_401_in_the_error_shape(client):
    response = client.get("/api/me")
    assert response.status_code == 401
    assert response.headers["content-type"].startswith("application/problem+json")
    assert response.json() == {
        "type": "about:blank",
        "title": "Unauthorized",
        "status": 401,
        "detail": "Sign in first.",
        "code": "not_signed_in",
    }


def test_a_tampered_cookie_is_refused(client, sign_in):
    sign_in("u5")
    assert client.get("/api/me").json()["id"] == "u5"
    forged = client.cookies.get("roundtable_session").replace("u5.", "u1.")
    client.cookies.clear()
    client.cookies.set("roundtable_session", forged)
    assert client.cookies.get("roundtable_session") == forged
    assert client.get("/api/me").status_code == 401


def test_an_unknown_user_cannot_sign_in(client):
    response = client.post("/api/auth/login", json={"user_id": "u99"})
    assert response.status_code == 422
    assert response.json()["code"] == "unknown_user"


def test_sign_in_only_accepts_json(client):
    response = client.post("/api/auth/login", data={"user_id": "u1"})
    assert response.status_code == 422
    assert response.json()["code"] == "invalid_input"


def test_sign_out_ends_the_session(client, sign_in):
    sign_in("u2")
    assert client.post("/api/auth/logout").status_code == 204
    assert client.get("/api/me").status_code == 401


def test_teams_list_needs_a_session(client):
    assert client.get("/api/teams").status_code == 401


def test_teams_list_shows_only_teams_the_user_can_open(client, sign_in):
    def team_ids(user_id: str) -> list[str]:
        return [team["id"] for team in sign_in(user_id).get("/api/teams").json()]

    assert team_ids("u2") == ["team_lead", "team_sales"]
    assert team_ids("u5") == ["team_lead"]
    assert team_ids("u1") == ["team_lead", "team_ops", "team_sales"]
