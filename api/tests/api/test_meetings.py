from datetime import timedelta

import pytest

MEETINGS = "/api/teams/team_lead/meetings"


@pytest.fixture
def started(sign_in):
    response = sign_in("u3").post(MEETINGS)
    assert response.status_code == 201
    return response.json()


def test_starting_makes_the_caller_facilitator_and_first_attendee(started):
    assert started["section"] == "scorecard"
    assert started["facilitator"] == {"id": "u3", "name": "Casey Cho"}
    assert [a["id"] for a in started["attendees"]] == ["u3"]
    assert started["section_minutes"] == {"scorecard": 5, "ids": 60, "conclude": 10}
    assert (
        started["started_at"]
        == started["section_started_at"]
        == started["server_time"]
        == "2026-11-11T15:00:00Z"
    )


def test_one_active_meeting_per_team(started, sign_in):
    response = sign_in("u2").post(MEETINGS)
    assert (response.status_code, response.json()["code"]) == (409, "meeting_active")


def test_observers_cannot_start_a_meeting(sign_in):
    assert sign_in("u5").post(MEETINGS).status_code == 403


def test_the_active_meeting_is_returned_and_404_when_there_is_none(started, sign_in):
    client = sign_in("u5")
    assert client.get(f"{MEETINGS}/active").json()["id"] == started["id"]
    none = sign_in("u2").get("/api/teams/team_sales/meetings/active")
    assert (none.status_code, none.json()["code"]) == (404, "no_active_meeting")


def test_anyone_who_can_read_the_team_can_join_and_joining_twice_is_harmless(started, sign_in):
    client = sign_in("u5")
    client.post(f"{MEETINGS}/{started['id']}/join")
    state = client.post(f"{MEETINGS}/{started['id']}/join").json()
    assert [a["id"] for a in state["attendees"]] == ["u3", "u5"]


def test_only_the_facilitator_advances_and_a_stale_advance_is_refused(started, sign_in, clock):
    meeting = f"{MEETINGS}/{started['id']}"
    refused = sign_in("u2").post(f"{meeting}/advance", json={"from_section": "scorecard"})
    assert (refused.status_code, refused.json()["code"]) == (403, "not_facilitator")

    client = sign_in("u3")
    clock.at += timedelta(minutes=6)
    advanced = client.post(f"{meeting}/advance", json={"from_section": "scorecard"}).json()
    assert (advanced["section"], advanced["section_started_at"]) == ("ids", "2026-11-11T15:06:00Z")
    stale = client.post(f"{meeting}/advance", json={"from_section": "scorecard"})
    assert (stale.status_code, stale.json()["code"]) == (409, "stale_section")
    client.post(f"{meeting}/advance", json={"from_section": "ids"})
    last = client.post(f"{meeting}/advance", json={"from_section": "conclude"})
    assert (last.status_code, last.json()["code"]) == (409, "last_section")


def test_ratings_happen_in_conclude_by_attending_admins_and_team_members(started, sign_in):
    meeting = f"{MEETINGS}/{started['id']}"
    sign_in("u5").post(f"{meeting}/join")
    casey = sign_in("u3")
    early = casey.put(f"{meeting}/rating", json={"rating": 8})
    assert (early.status_code, early.json()["code"]) == (409, "not_in_conclude")

    casey.post(f"{meeting}/advance", json={"from_section": "scorecard"})
    casey.post(f"{meeting}/advance", json={"from_section": "ids"})
    assert casey.put(f"{meeting}/rating", json={"rating": 11}).status_code == 422
    assert casey.put(f"{meeting}/rating", json={"rating": 8}).json()["average_rating"] == "8.0"
    changed = casey.put(f"{meeting}/rating", json={"rating": 9}).json()
    assert (changed["ratings"], changed["average_rating"]) == ([{"user_id": "u3", "rating": 9}], "9.0")

    assert sign_in("u5").put(f"{meeting}/rating", json={"rating": 7}).status_code == 403
    absent = sign_in("u4").put(f"{meeting}/rating", json={"rating": 7})
    assert (absent.status_code, absent.json()["code"]) == (409, "not_attending")


def test_ending_stores_the_summary_and_frees_the_team_for_a_new_meeting(started, sign_in, clock):
    meeting = f"{MEETINGS}/{started['id']}"
    casey = sign_in("u3")
    clock.at += timedelta(minutes=10)
    casey.post("/api/teams/team_lead/issues/i3/solve", json={"resolution_note": "Decided in the meeting"})
    casey.post("/api/teams/team_lead/issues/i1/todos", json={"title": "Send the offer", "owner_id": "u2"})
    casey.post(f"{meeting}/advance", json={"from_section": "scorecard"})
    casey.post(f"{meeting}/advance", json={"from_section": "ids"})
    casey.put(f"{meeting}/rating", json={"rating": 9})
    clock.at += timedelta(minutes=50)

    assert sign_in("u2").post(f"{meeting}/end").status_code == 403
    casey = sign_in("u3")
    ended = casey.post(f"{meeting}/end").json()
    assert ended["ended_at"] == "2026-11-11T16:00:00Z"

    summary = casey.get(f"{meeting}/summary").json()
    assert summary["scorecard_week"] == "2026-11-02"
    assert summary["issues_solved"] == ["i3"]
    assert summary["todos_created"] == ["t100"]
    assert (summary["attendee_ids"], summary["rating"]) == (["u3"], 9.0)
    again = casey.post(f"{meeting}/end")
    assert (again.status_code, again.json()["code"]) == (409, "meeting_ended")
    assert casey.post(MEETINGS).status_code == 201


def test_a_seeded_meetings_summary_is_returned_unchanged(sign_in):
    summary = sign_in("u2").get(f"{MEETINGS}/mt2/summary").json()
    assert summary["rating"] == 8.3 and summary["issues_solved"] == ["i6"]


def test_an_active_meeting_has_no_summary_yet(started, sign_in):
    response = sign_in("u3").get(f"{MEETINGS}/{started['id']}/summary")
    assert (response.status_code, response.json()["code"]) == (409, "meeting_not_ended")
