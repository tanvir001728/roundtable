TODOS = "/api/teams/team_lead/todos"


def by_id(todos: list[dict]) -> dict[str, dict]:
    return {todo["id"]: todo for todo in todos}


def test_todos_flag_overdue_ones_and_show_last_weeks_completion(sign_in):
    body = sign_in("u2").get(TODOS).json()
    todos = by_id(body["todos"])
    assert todos["t12"]["overdue"] and todos["t31"]["overdue"]
    assert todos["t30"]["overdue"] is False
    assert body["last_closed_week"] == {
        "week": "2026-11-02",
        "completion": {"due": 10, "done": 9, "rate_percent": 90, "meets_target": True},
    }


def test_marking_a_todo_done_and_undoing_it(sign_in):
    client = sign_in("u2")
    done = client.post(f"{TODOS}/t12/done")
    assert done.status_code == 200
    assert (done.json()["done_at"], done.json()["overdue"]) == ("2026-11-11T15:00:00Z", False)
    undone = client.delete(f"{TODOS}/t12/done")
    assert (undone.json()["done_at"], undone.json()["overdue"]) == (None, True)


def test_observers_cannot_tick_todos_and_other_teams_todos_are_hidden(sign_in):
    assert sign_in("u5").post(f"{TODOS}/t12/done").status_code == 403
    response = sign_in("u1").post(f"{TODOS}/t40/done")
    assert (response.status_code, response.json()["code"]) == (404, "todo_not_found")


def test_rocks_show_the_current_quarter_with_computed_status_and_progress(sign_in):
    rocks = {rock["id"]: rock for rock in sign_in("u2").get("/api/teams/team_lead/rocks").json()}
    assert list(rocks) == ["r1", "r2", "r3", "r4", "r5"]
    summary = {rock_id: (rock["status"], rock["progress_percent"]) for rock_id, rock in rocks.items()}
    assert summary == {
        "r1": ("on_track", 33),
        "r2": ("off_track", 13),
        "r3": ("complete", 100),
        "r4": ("off_track", 0),
        "r5": ("on_track", 0),
    }
    assert [ms["id"] for ms in rocks["r1"]["milestones"]] == ["ms1", "ms2", "ms3"]
    assert rocks["r1"]["owner"]["id"] and rocks["r1"]["quarter"] == "2026-Q4"
