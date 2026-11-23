from datetime import date

from app import models as m
from app.schemas import PersonOut, TodoOut


def to_out(todo: m.Todo, owner: m.User, today: date) -> TodoOut:
    return TodoOut(
        id=todo.id,
        title=todo.title,
        owner=PersonOut.model_validate(owner),
        due_date=todo.due_date,
        created_at=todo.created_at,
        done_at=todo.done_at,
        source_issue_id=todo.source_issue_id,
        overdue=todo.done_at is None and todo.due_date < today,
    )
