ISSUES = "/api/teams/team_lead/issues"


def open_ids(client) -> list[str]:
    return [issue["id"] for issue in client.get(ISSUES).json()]


def test_open_issues_come_in_issue_order(sign_in):
    assert open_ids(sign_in("u2")) == ["i2", "i1", "i5", "i3", "i4"]


def test_solved_issues_come_newest_first_with_their_notes(sign_in):
    solved = sign_in("u2").get(ISSUES, params={"status": "solved"}).json()
    assert [issue["id"] for issue in solved] == ["i6", "i7"]
    assert all(issue["solved_at"] and issue["resolution_note"] for issue in solved)


def test_creating_an_issue_trims_the_title_and_makes_the_caller_the_owner(sign_in):
    client = sign_in("u2")
    response = client.post(ISSUES, json={"title": "  Hire a recruiter  ", "priority": 3})
    assert response.status_code == 201
    issue = response.json()
    assert issue["title"] == "Hire a recruiter"
    assert issue["owner"] == {"id": "u2", "name": "Blake Brooks"}
    assert (issue["priority"], issue["source"]) == (3, None)
    assert open_ids(client) == ["i2", "i1", "i5", "i3", issue["id"], "i4"]


def test_issue_input_is_validated(sign_in):
    client = sign_in("u2")
    for body in (
        {"title": "   "},
        {"title": "x" * 201},
        {"title": "Ok", "priority": 6},
        {"title": "Ok", "priority": 0},
    ):
        response = client.post(ISSUES, json=body)
        assert (response.status_code, response.json()["code"]) == (422, "invalid_input")


def test_setting_and_clearing_a_priority_reorders_the_list(sign_in):
    client = sign_in("u2")
    seen = next(i["version"] for i in client.get(ISSUES).json() if i["id"] == "i4")
    response = client.patch(f"{ISSUES}/i4", json={"priority": 5, "version": seen})
    assert (response.status_code, response.json()["priority"]) == (200, 5)
    assert open_ids(client) == ["i4", "i2", "i1", "i5", "i3"]
    cleared = client.patch(f"{ISSUES}/i4", json={"priority": None, "version": response.json()["version"]})
    assert cleared.json()["priority"] is None


def test_solving_needs_a_note_and_moves_the_issue_to_the_solved_list(sign_in):
    client = sign_in("u2")
    assert client.post(f"{ISSUES}/i3/solve", json={"resolution_note": "  "}).status_code == 422
    response = client.post(f"{ISSUES}/i3/solve", json={"resolution_note": "Agreed a new process"})
    assert response.status_code == 200
    assert response.json()["solved_at"] == "2026-11-11T15:00:00Z"
    assert "i3" not in open_ids(client)
    again = client.post(f"{ISSUES}/i3/solve", json={"resolution_note": "Twice"})
    assert (again.status_code, again.json()["code"]) == (409, "issue_solved")


def test_an_issue_from_another_team_is_not_found_through_this_team(sign_in):
    response = sign_in("u1").post(f"{ISSUES}/i8/solve", json={"resolution_note": "Not ours"})
    assert (response.status_code, response.json()["code"]) == (404, "issue_not_found")


def test_observers_cannot_change_issues(sign_in):
    client = sign_in("u5")
    assert client.get(ISSUES).status_code == 200
    assert client.post(ISSUES, json={"title": "Nope"}).status_code == 403
    assert client.post(f"{ISSUES}/i3/solve", json={"resolution_note": "Nope"}).status_code == 403


def test_a_todo_from_an_issue_is_due_in_seven_days_and_linked(sign_in):
    response = sign_in("u2").post(f"{ISSUES}/i1/todos", json={"title": "Call the bank", "owner_id": "u3"})
    assert response.status_code == 201
    todo = response.json()
    assert (todo["due_date"], todo["source_issue_id"]) == ("2026-11-18", "i1")
    assert todo["owner"] == {"id": "u3", "name": "Casey Cho"}
    assert todo["done_at"] is None and todo["overdue"] is False


def test_todo_owners_are_admins_and_the_teams_own_team_members(sign_in):
    client = sign_in("u2")
    for outsider in ("u5", "u6"):
        response = client.post(f"{ISSUES}/i1/todos", json={"title": "Follow up", "owner_id": outsider})
        assert (response.status_code, response.json()["code"]) == (422, "owner_not_eligible")
    admin_owned = client.post(
        "/api/teams/team_sales/issues/i8/todos", json={"title": "Review", "owner_id": "u1"}
    )
    assert admin_owned.status_code == 201


def test_a_todo_can_be_added_to_a_solved_issue(sign_in):
    response = sign_in("u3").post(
        f"{ISSUES}/i6/todos", json={"title": "Check the next run", "owner_id": "u3"}
    )
    assert response.status_code == 201
