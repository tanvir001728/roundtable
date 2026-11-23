def test_health(client):
    response = client.get("/api/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


def test_an_unknown_route_uses_the_error_shape(client):
    response = client.get("/api/nope")
    assert response.status_code == 404
    assert response.json() == {
        "type": "about:blank",
        "title": "Not Found",
        "status": 404,
        "detail": "Not Found",
        "code": "not_found",
    }


def test_invalid_input_lists_each_problem(client):
    response = client.post("/api/auth/login", json={})
    assert response.status_code == 422
    body = response.json()
    assert body["code"] == "invalid_input"
    assert body["errors"] == [{"field": "user_id", "message": "Field required"}]
