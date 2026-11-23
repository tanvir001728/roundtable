from dataclasses import asdict

from fastapi import APIRouter
from sqlalchemy import select
from sqlalchemy.orm import Session

from app import events, todos
from app import models as m
from app.access import CanRead, CanWrite
from app.clock import ClockDep
from app.company import company_zone
from app.db import DbSession
from app.errors import ApiError
from app.rules import completion
from app.schemas import CompletionOut, TodoListOut, TodoOut, WeekCompletionOut
from app.timeutil import last_closed_week, local_day, week_bounds_utc

router = APIRouter(prefix="/api/teams/{team_id}/todos", tags=["todos"])


def _todo(db: Session, team_id: str, todo_id: str) -> m.Todo:
    todo = db.scalars(select(m.Todo).where(m.Todo.id == todo_id, m.Todo.team_id == team_id)).one_or_none()
    if todo is None:
        raise ApiError(404, "todo_not_found", "No such To-Do in this team.")
    return todo


@router.get("", response_model=TodoListOut)
def list_todos(access: CanRead, db: DbSession, clock: ClockDep) -> TodoListOut:
    zone, now = company_zone(db), clock.now()
    today, week = local_day(now, zone), last_closed_week(now, zone)
    team_todos = sorted(
        db.scalars(select(m.Todo).where(m.Todo.team_id == access.team.id)), key=lambda t: (t.due_date, t.id)
    )
    owners = {
        u.id: u for u in db.scalars(select(m.User).where(m.User.id.in_({t.owner_id for t in team_todos})))
    }
    result = completion(team_todos, week, week_bounds_utc(week, zone)[1])
    return TodoListOut(
        todos=[todos.to_out(t, owners[t.owner_id], today) for t in team_todos],
        last_closed_week=WeekCompletionOut(
            week=week, completion=None if result is None else CompletionOut(**asdict(result))
        ),
    )


@router.post("/{todo_id}/done", response_model=TodoOut)
def mark_done(access: CanWrite, todo_id: str, db: DbSession, clock: ClockDep) -> TodoOut:
    todo = _todo(db, access.team.id, todo_id)
    now = clock.now()
    if todo.done_at is None:
        todo.done_at = now
        events.notify(db, access.team.id, "todos")
        db.commit()
    return todos.to_out(todo, db.get(m.User, todo.owner_id), local_day(now, company_zone(db)))


@router.delete("/{todo_id}/done", response_model=TodoOut)
def undo_done(access: CanWrite, todo_id: str, db: DbSession, clock: ClockDep) -> TodoOut:
    todo = _todo(db, access.team.id, todo_id)
    if todo.done_at is not None:
        todo.done_at = None
        events.notify(db, access.team.id, "todos")
        db.commit()
    return todos.to_out(todo, db.get(m.User, todo.owner_id), local_day(clock.now(), company_zone(db)))
