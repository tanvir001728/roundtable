import pytest
from sqlalchemy import text
from sqlalchemy.exc import IntegrityError

ISSUE = (
    "INSERT INTO issues (id, team_id, title, owner_id, created_at{cols}) "
    "VALUES ('{id}', '{team}', 'Test', 'u2', now(){vals})"
)
CELL = ", source_measurable_id, source_week_start"


def issue(team: str = "team_lead", cols: str = "", vals: str = "", id: str = "x1") -> str:
    return ISSUE.format(id=id, team=team, cols=cols, vals=vals)


REFUSED = {
    "issues_priority_range": issue(cols=", priority", vals=", 7"),
    "issues_solved_has_note": issue(cols=", solved_at", vals=", now()"),
    "issues_solved_has_note (blank)": issue(cols=", solved_at, resolution_note", vals=", now(), '   '"),
    "one_open_issue_per_cell": issue(cols=CELL, vals=", 'm1', '2026-11-02'"),
    "issues_source_measurable_fkey": issue(team="team_sales", cols=CELL, vals=", 'm1', '2026-10-26'"),
    "scores_week_is_monday": (
        "INSERT INTO scores (measurable_id, week_start, value) VALUES ('m1', '2026-11-10', 5)"
    ),
    "scores_updated_together": (
        "UPDATE scores SET updated_at = now() WHERE measurable_id = 'm5' AND week_start = '2026-11-09'"
    ),
    "meeting_ratings_attendee_fkey": (
        "INSERT INTO meeting_ratings (meeting_id, user_id, rating) VALUES ('mt1', 'u6', 8)"
    ),
    "meeting_ratings_range": (
        "UPDATE meeting_ratings SET rating = 11 WHERE meeting_id = 'mt1' AND user_id = 'u1'"
    ),
    "one_active_meeting_per_team": (
        "INSERT INTO meetings (team_id, facilitator_id, started_at, current_section, section_started_at) "
        "VALUES ('team_ops', 'u4', now(), 'scorecard', now()), ('team_ops', 'u8', now(), 'scorecard', now())"
    ),
    "meetings_summary_when_ended": (
        "INSERT INTO meetings (team_id, facilitator_id, started_at, ended_at) "
        "VALUES ('team_ops', 'u4', now(), now())"
    ),
    "joined_at": "INSERT INTO meeting_attendees (meeting_id, user_id) VALUES ('mt1', 'u9')",
}


@pytest.mark.parametrize("constraint", list(REFUSED))
def test_the_database_refuses_the_bad_row(db, constraint):
    with pytest.raises(IntegrityError) as refused:
        with db.begin_nested():
            db.execute(text(REFUSED[constraint]))
    assert constraint.split(" ")[0] in str(refused.value)


def test_a_new_open_issue_is_allowed_in_a_free_cell_and_where_the_issue_was_solved(db):
    with db.begin_nested():
        db.execute(text(issue(cols=CELL, vals=", 'm3', '2026-11-02'")))
        db.execute(text(issue(cols=CELL, vals=", 'm4', '2026-10-26'", id="x2")))
    db.rollback()
