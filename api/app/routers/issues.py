from datetime import timedelta
from typing import Literal

from fastapi import APIRouter
from sqlalchemy import select, update
from sqlalchemy.orm import Session

from app import events, issues
from app import models as m
from app.access import CanRead, CanWrite, eligible_owners
from app.clock import ClockDep
from app.company import company_zone
from app.db import DbSession
from app.errors import ApiError
from app.rules import issue_order
from app.schemas import IssueIn, IssueOut, PersonOut, PriorityIn, SolveIn, TodoIn, TodoOut
from app.timeutil import local_day

router = APIRouter(prefix="/api/teams/{team_id}/issues", tags=["issues"])


def _owners(db: Session, owner_ids: set[str]) -> dict[str, m.User]:
    return {u.id: u for u in db.scalars(select(m.User).where(m.User.id.in_(owner_ids)))}


def _issue(db: Session, team_id: str, issue_id: str) -> m.Issue:
    issue = db.scalars(
        select(m.Issue).where(m.Issue.id == issue_id, m.Issue.team_id == team_id)
    ).one_or_none()
    if issue is None:
        raise ApiError(404, "issue_not_found", "No such Issue in this team.")
    return issue


def _unsolved(issue: m.Issue) -> None:
    if issue.solved_at is not None:
        raise ApiError(409, "issue_solved", "This Issue is already solved.")


@router.get("", response_model=list[IssueOut])
def list_issues(access: CanRead, db: DbSession, status: Literal["open", "solved"] = "open") -> list[IssueOut]:
    team_issues = list(db.scalars(select(m.Issue).where(m.Issue.team_id == access.team.id)))
    owners = _owners(db, {i.owner_id for i in team_issues})
    if status == "open":
        by_id = {i.id: i for i in team_issues}
        ordered = [by_id[issue_id] for issue_id in issue_order(team_issues)]
    else:
        solved = [i for i in team_issues if i.solved_at is not None]
        ordered = sorted(solved, key=lambda i: (i.solved_at, i.id), reverse=True)
    return [issues.to_out(i, owners[i.owner_id]) for i in ordered]


@router.post("", response_model=IssueOut, status_code=201)
def create_issue(access: CanWrite, body: IssueIn, db: DbSession, clock: ClockDep) -> IssueOut:
    issue = m.Issue(
        team_id=access.team.id,
        title=body.title,
        owner_id=access.user.id,
        priority=body.priority,
        created_at=clock.now(),
    )
    db.add(issue)
    events.notify(db, access.team.id, "issues")
    db.commit()
    return issues.to_out(issue, access.user)


@router.patch("/{issue_id}", response_model=IssueOut)
def set_priority(access: CanWrite, issue_id: str, body: PriorityIn, db: DbSession) -> IssueOut:
    issue = _issue(db, access.team.id, issue_id)
    _unsolved(issue)
    changed = db.execute(
        update(m.Issue)
        .where(m.Issue.id == issue.id, m.Issue.version == body.version, m.Issue.solved_at.is_(None))
        .values(priority=body.priority, version=m.EDIT_VERSIONS.next_value())
        .returning(m.Issue.id)
    ).scalar_one_or_none()
    if changed is None:
        db.rollback()
        current = _issue(db, access.team.id, issue_id)
        _unsolved(current)
        now = "removed" if current.priority is None else f"changed to P{current.priority}"
        raise ApiError(
            409,
            "edit_conflict",
            f"This Issue's priority was {now} while you were choosing, so yours wasn't saved.",
        )
    events.notify(db, access.team.id, "issues")
    db.commit()
    db.refresh(issue)
    return issues.to_out(issue, db.get(m.User, issue.owner_id))


@router.post("/{issue_id}/solve", response_model=IssueOut)
def solve_issue(access: CanWrite, issue_id: str, body: SolveIn, db: DbSession, clock: ClockDep) -> IssueOut:
    issue = _issue(db, access.team.id, issue_id)
    _unsolved(issue)
    issue.solved_at = clock.now()
    issue.resolution_note = body.resolution_note
    issue.version = m.EDIT_VERSIONS.next_value()
    events.notify(db, access.team.id, "issues")
    db.commit()
    return issues.to_out(issue, db.get(m.User, issue.owner_id))


@router.post("/{issue_id}/todos", response_model=TodoOut, status_code=201)
def add_todo(access: CanWrite, issue_id: str, body: TodoIn, db: DbSession, clock: ClockDep) -> TodoOut:
    issue = _issue(db, access.team.id, issue_id)
    owner = next((u for u in eligible_owners(db, access.team.id) if u.id == body.owner_id), None)
    if owner is None:
        raise ApiError(
            422, "owner_not_eligible", "A To-Do's owner must be an Admin or one of this team's Team Members."
        )
    now = clock.now()
    todo = m.Todo(
        team_id=access.team.id,
        title=body.title,
        owner_id=owner.id,
        due_date=local_day(now, company_zone(db)) + timedelta(days=7),
        created_at=now,
        source_issue_id=issue.id,
    )
    db.add(todo)
    events.notify(db, access.team.id, "todos")
    db.commit()
    return TodoOut(
        id=todo.id,
        title=todo.title,
        owner=PersonOut.model_validate(owner),
        due_date=todo.due_date,
        created_at=todo.created_at,
        done_at=None,
        source_issue_id=issue.id,
        overdue=False,
    )
