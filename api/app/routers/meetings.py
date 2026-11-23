from typing import Annotated

from fastapi import APIRouter, Depends
from sqlalchemy import select, update
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.orm import Session

from app import meetings
from app import models as m
from app.access import CanRead, CanWrite
from app.clock import ClockDep
from app.company import company_zone
from app.db import DbSession
from app.errors import ApiError
from app.schemas import AdvanceIn, MeetingStateOut, RatingIn

router = APIRouter(prefix="/api/teams/{team_id}/meetings", tags=["meetings"])


def _meeting(db: Session, team_id: str, meeting_id: str) -> m.Meeting:
    meeting = db.scalars(
        select(m.Meeting).where(m.Meeting.id == meeting_id, m.Meeting.team_id == team_id)
    ).one_or_none()
    if meeting is None:
        raise ApiError(404, "meeting_not_found", "No such meeting in this team.")
    return meeting


def _facilitator(meeting: m.Meeting, user: m.User) -> None:
    if meeting.facilitator_id != user.id:
        raise ApiError(403, "not_facilitator", "Only the facilitator can do this.")


def _facilitated(access: CanRead, meeting_id: str, db: DbSession) -> m.Meeting:
    meeting = _meeting(db, access.team.id, meeting_id)
    _facilitator(meeting, access.user)
    return meeting


FacilitatedMeeting = Annotated[m.Meeting, Depends(_facilitated)]


def _still_running(meeting: m.Meeting) -> None:
    if meeting.ended_at is not None:
        raise ApiError(409, "meeting_ended", "This meeting has ended.")


@router.get("/active", response_model=MeetingStateOut)
def active_meeting(access: CanRead, db: DbSession, clock: ClockDep) -> MeetingStateOut:
    meeting = db.scalars(
        select(m.Meeting).where(m.Meeting.team_id == access.team.id, m.Meeting.ended_at.is_(None))
    ).one_or_none()
    if meeting is None:
        raise ApiError(404, "no_active_meeting", "This team has no active meeting.")
    return meetings.state(db, meeting, clock.now())


@router.post("", response_model=MeetingStateOut, status_code=201)
def start_meeting(access: CanWrite, db: DbSession, clock: ClockDep) -> MeetingStateOut:
    now = clock.now()
    stmt = (
        insert(m.Meeting)
        .values(
            team_id=access.team.id,
            facilitator_id=access.user.id,
            started_at=now,
            current_section="scorecard",
            section_started_at=now,
        )
        .on_conflict_do_nothing(index_elements=[m.Meeting.team_id], index_where=m.Meeting.ended_at.is_(None))
        .returning(m.Meeting.id)
    )
    meeting_id = db.execute(stmt).scalar_one_or_none()
    if meeting_id is None:
        db.rollback()
        raise ApiError(409, "meeting_active", "This team already has an active meeting.")
    db.add(m.MeetingAttendee(meeting_id=meeting_id, user_id=access.user.id, joined_at=now))
    current = meetings.publish(db, db.get(m.Meeting, meeting_id), now)
    db.commit()
    return current


@router.post("/{meeting_id}/join", response_model=MeetingStateOut)
def join_meeting(access: CanRead, meeting_id: str, db: DbSession, clock: ClockDep) -> MeetingStateOut:
    meeting = _meeting(db, access.team.id, meeting_id)
    _still_running(meeting)
    now = clock.now()
    db.execute(
        insert(m.MeetingAttendee)
        .values(meeting_id=meeting.id, user_id=access.user.id, joined_at=now)
        .on_conflict_do_nothing()
    )
    current = meetings.publish(db, meeting, now)
    db.commit()
    return current


@router.post("/{meeting_id}/advance", response_model=MeetingStateOut)
def advance_meeting(
    meeting: FacilitatedMeeting, body: AdvanceIn, db: DbSession, clock: ClockDep
) -> MeetingStateOut:
    _still_running(meeting)
    if body.from_section == "conclude":
        raise ApiError(409, "last_section", "Conclude is the last section; end the meeting instead.")
    now = clock.now()
    following = meetings.SECTIONS[meetings.SECTIONS.index(body.from_section) + 1]
    moved = db.execute(
        update(m.Meeting)
        .where(
            m.Meeting.id == meeting.id,
            m.Meeting.current_section == body.from_section,
            m.Meeting.ended_at.is_(None),
        )
        .values(current_section=following, section_started_at=now)
        .returning(m.Meeting.id)
    ).scalar_one_or_none()
    if moved is None:
        db.rollback()
        raise ApiError(409, "stale_section", "The meeting already moved on; refresh to see where it is.")
    db.refresh(meeting)
    current = meetings.publish(db, meeting, now)
    db.commit()
    return current


@router.put("/{meeting_id}/rating", response_model=MeetingStateOut)
def rate_meeting(
    access: CanWrite, meeting_id: str, body: RatingIn, db: DbSession, clock: ClockDep
) -> MeetingStateOut:
    meeting = _meeting(db, access.team.id, meeting_id)
    _still_running(meeting)
    if meeting.current_section != "conclude":
        raise ApiError(409, "not_in_conclude", "Ratings happen in Conclude.")
    if db.get(m.MeetingAttendee, (meeting.id, access.user.id)) is None:
        raise ApiError(409, "not_attending", "Join the meeting before rating it.")
    now = clock.now()
    stmt = insert(m.MeetingRating).values(
        meeting_id=meeting.id, user_id=access.user.id, rating=body.rating, updated_at=now
    )
    db.execute(
        stmt.on_conflict_do_update(
            index_elements=[m.MeetingRating.meeting_id, m.MeetingRating.user_id],
            set_={"rating": stmt.excluded.rating, "updated_at": stmt.excluded.updated_at},
        )
    )
    current = meetings.publish(db, meeting, now)
    db.commit()
    return current


@router.post("/{meeting_id}/end", response_model=MeetingStateOut)
def end_meeting(meeting: FacilitatedMeeting, db: DbSession, clock: ClockDep) -> MeetingStateOut:
    _still_running(meeting)
    now = clock.now()
    summary = meetings.summary(db, meeting, now, company_zone(db))
    meeting.ended_at = now
    meeting.summary = summary
    current = meetings.publish(db, meeting, now)
    db.commit()
    return current


@router.get("/{meeting_id}/summary")
def meeting_summary(access: CanRead, meeting_id: str, db: DbSession) -> dict:
    meeting = _meeting(db, access.team.id, meeting_id)
    if meeting.summary is None:
        raise ApiError(409, "meeting_not_ended", "The summary is written when the meeting ends.")
    return meeting.summary
