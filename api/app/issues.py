from datetime import date, datetime

from sqlalchemy import select
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.orm import Session

from app import models as m
from app.schemas import IssueOut, PersonOut, SourceOut


def cell_title(measurable_name: str, week: date) -> str:
    return f"{measurable_name}, week of {week:%b} {week.day}"


def open_issue_for_cell(
    db: Session, team_id: str, measurable: m.Measurable, week: date, owner_id: str, now: datetime
) -> tuple[m.Issue, bool]:
    stmt = (
        insert(m.Issue)
        .values(
            team_id=team_id,
            title=cell_title(measurable.name, week),
            owner_id=owner_id,
            created_at=now,
            source_measurable_id=measurable.id,
            source_week_start=week,
        )
        .on_conflict_do_nothing(
            index_elements=[m.Issue.source_measurable_id, m.Issue.source_week_start],
            index_where=m.Issue.solved_at.is_(None),
        )
        .returning(m.Issue.id)
    )
    new_id = db.execute(stmt).scalar_one_or_none()
    if new_id is not None:
        return db.get(m.Issue, new_id), True
    existing = db.scalars(
        select(m.Issue).where(
            m.Issue.source_measurable_id == measurable.id,
            m.Issue.source_week_start == week,
            m.Issue.solved_at.is_(None),
        )
    ).one()
    return existing, False


def to_out(issue: m.Issue, owner: m.User) -> IssueOut:
    source = None
    if issue.source_measurable_id is not None:
        source = SourceOut(measurable_id=issue.source_measurable_id, week_start=issue.source_week_start)
    return IssueOut(
        id=issue.id,
        title=issue.title,
        owner=PersonOut.model_validate(owner),
        priority=issue.priority,
        created_at=issue.created_at,
        solved_at=issue.solved_at,
        resolution_note=issue.resolution_note,
        source=source,
        version=issue.version,
    )
