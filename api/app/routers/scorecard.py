from datetime import date

from fastapi import APIRouter, Response
from sqlalchemy import select
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.orm import Session

from app import events, issues
from app import models as m
from app.access import CanRead, CanWrite
from app.clock import ClockDep
from app.company import company_zone
from app.db import DbSession
from app.errors import ApiError
from app.rules import goal_of, measurable_status
from app.schemas import CellOut, GoalOut, IssueOut, PersonOut, ScorecardOut, ScorecardRowOut, ScoreIn
from app.timeutil import current_week, week_window

router = APIRouter(prefix="/api/teams/{team_id}", tags=["scorecard"])


def _open_issues(db: Session, team_id: str) -> dict[tuple[str, date], str]:
    query = select(m.Issue).where(
        m.Issue.team_id == team_id, m.Issue.solved_at.is_(None), m.Issue.source_measurable_id.is_not(None)
    )
    return {(i.source_measurable_id, i.source_week_start): i.id for i in db.scalars(query)}


def _measurable(db: Session, team_id: str, measurable_id: str) -> m.Measurable:
    measurable = db.scalars(
        select(m.Measurable).where(m.Measurable.id == measurable_id, m.Measurable.team_id == team_id)
    ).one_or_none()
    if measurable is None:
        raise ApiError(404, "measurable_not_found", "No such Measurable in this team.")
    return measurable


def _editable_week(week_start: date, weeks: list[date]) -> None:
    if week_start.weekday() != 0:
        raise ApiError(422, "not_a_monday", "A week is named by its Monday.")
    if week_start not in weeks:
        raise ApiError(422, "week_out_of_range", "Only the 13 weeks on the Scorecard can be edited.")


@router.get("/scorecard", response_model=ScorecardOut)
def get_scorecard(access: CanRead, db: DbSession, clock: ClockDep) -> ScorecardOut:
    zone, now = company_zone(db), clock.now()
    weeks, this_week = week_window(now, zone), current_week(now, zone)
    measurables = sorted(
        db.scalars(select(m.Measurable).where(m.Measurable.team_id == access.team.id)), key=lambda x: x.id
    )
    scores = {
        (s.measurable_id, s.week_start): s.value
        for s in db.scalars(select(m.Score).where(m.Score.measurable_id.in_([x.id for x in measurables])))
    }
    open_issues = _open_issues(db, access.team.id)
    owners = {
        u.id: u for u in db.scalars(select(m.User).where(m.User.id.in_([x.owner_id for x in measurables])))
    }

    rows = []
    for x in measurables:
        cells = [
            CellOut(
                week=week,
                value=scores.get((x.id, week)),
                status=measurable_status(goal_of(x), scores.get((x.id, week)), week, this_week),
                open_issue_id=open_issues.get((x.id, week)),
            )
            for week in weeks
        ]
        rows.append(
            ScorecardRowOut(
                id=x.id,
                name=x.name,
                unit=x.unit,
                owner=PersonOut.model_validate(owners[x.owner_id]),
                goal=GoalOut(type=x.goal_type, value=x.goal_value, min=x.goal_min, max=x.goal_max),
                cells=cells,
            )
        )
    return ScorecardOut(current_week=this_week, weeks=weeks, measurables=rows)


@router.put("/measurables/{measurable_id}/scores/{week_start}", response_model=CellOut)
def save_score(
    access: CanWrite, measurable_id: str, week_start: date, body: ScoreIn, db: DbSession, clock: ClockDep
) -> CellOut:
    zone, now = company_zone(db), clock.now()
    measurable = _measurable(db, access.team.id, measurable_id)
    _editable_week(week_start, week_window(now, zone))

    stmt = insert(m.Score).values(
        measurable_id=measurable.id,
        week_start=week_start,
        value=body.value,
        updated_at=now,
        updated_by=access.user.id,
    )
    stmt = stmt.on_conflict_do_update(
        index_elements=[m.Score.measurable_id, m.Score.week_start],
        set_={
            "value": stmt.excluded.value,
            "updated_at": stmt.excluded.updated_at,
            "updated_by": stmt.excluded.updated_by,
        },
    )
    db.execute(stmt)
    events.notify(db, access.team.id, "scores")
    db.commit()

    return CellOut(
        week=week_start,
        value=body.value,
        status=measurable_status(goal_of(measurable), body.value, week_start, current_week(now, zone)),
        open_issue_id=_open_issues(db, access.team.id).get((measurable.id, week_start)),
    )


@router.delete("/measurables/{measurable_id}/scores/{week_start}", status_code=204)
def clear_score(
    access: CanWrite, measurable_id: str, week_start: date, db: DbSession, clock: ClockDep
) -> Response:
    measurable = _measurable(db, access.team.id, measurable_id)
    _editable_week(week_start, week_window(clock.now(), company_zone(db)))
    score = db.get(m.Score, (measurable.id, week_start))
    if score is not None:
        db.delete(score)
        events.notify(db, access.team.id, "scores")
        db.commit()
    return Response(status_code=204)


@router.post(
    "/measurables/{measurable_id}/weeks/{week_start}/issue",
    response_model=IssueOut,
    status_code=201,
    responses={
        200: {"model": IssueOut, "description": "The cell already had an open Issue, which is returned"}
    },
)
def make_issue(
    access: CanWrite, measurable_id: str, week_start: date, response: Response, db: DbSession, clock: ClockDep
) -> IssueOut:
    zone, now = company_zone(db), clock.now()
    measurable = _measurable(db, access.team.id, measurable_id)
    _editable_week(week_start, week_window(now, zone))
    score = db.get(m.Score, (measurable.id, week_start))
    status = measurable_status(
        goal_of(measurable), score.value if score else None, week_start, current_week(now, zone)
    )
    if status != "off_track":
        raise ApiError(409, "not_off_track", "Only an off-track cell can be made an Issue.")

    issue, created = issues.open_issue_for_cell(
        db, access.team.id, measurable, week_start, access.user.id, now
    )
    if created:
        events.notify(db, access.team.id, "issues")
    db.commit()
    response.status_code = 201 if created else 200
    return issues.to_out(issue, db.get(m.User, issue.owner_id))
