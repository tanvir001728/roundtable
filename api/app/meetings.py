from datetime import datetime
from zoneinfo import ZoneInfo

from sqlalchemy import select
from sqlalchemy.orm import Session

from app import events
from app import models as m
from app.rules import MeetingSummary, meeting_rating, meeting_summary
from app.schemas import MeetingStateOut, PersonOut, RatingOut, UserOut

SECTIONS = ("scorecard", "ids", "conclude")
SECTION_MINUTES = {"scorecard": 5, "ids": 60, "conclude": 10}


def state(db: Session, meeting: m.Meeting, now: datetime) -> MeetingStateOut:
    attendees = db.scalars(
        select(m.User)
        .join(m.MeetingAttendee, m.MeetingAttendee.user_id == m.User.id)
        .where(m.MeetingAttendee.meeting_id == meeting.id)
        .order_by(m.MeetingAttendee.joined_at, m.User.id)
    )
    ratings = list(
        db.scalars(
            select(m.MeetingRating)
            .where(m.MeetingRating.meeting_id == meeting.id)
            .order_by(m.MeetingRating.user_id)
        )
    )
    return MeetingStateOut(
        id=meeting.id,
        team_id=meeting.team_id,
        facilitator=PersonOut.model_validate(db.get(m.User, meeting.facilitator_id)),
        section=meeting.current_section,
        section_started_at=meeting.section_started_at,
        section_minutes=SECTION_MINUTES,
        started_at=meeting.started_at,
        ended_at=meeting.ended_at,
        attendees=[UserOut.model_validate(user) for user in attendees],
        ratings=[RatingOut(user_id=r.user_id, rating=r.rating) for r in ratings],
        average_rating=meeting_rating(r.rating for r in ratings),
        server_time=now,
    )


def publish(db: Session, meeting: m.Meeting, now: datetime) -> MeetingStateOut:
    current = state(db, meeting, now)
    events.notify(db, meeting.team_id, "meeting", meeting=current.model_dump(mode="json"))
    return current


def summary(db: Session, meeting: m.Meeting, ended_at: datetime, zone: ZoneInfo) -> MeetingSummary:
    team_id = meeting.team_id
    measurables = list(db.scalars(select(m.Measurable).where(m.Measurable.team_id == team_id)))
    scores = {
        (s.measurable_id, s.week_start): s.value
        for s in db.scalars(select(m.Score).join(m.Measurable).where(m.Measurable.team_id == team_id))
    }
    return meeting_summary(
        started_at=meeting.started_at,
        ended_at=ended_at,
        zone=zone,
        measurables=measurables,
        scores=scores,
        issues=db.scalars(select(m.Issue).where(m.Issue.team_id == team_id)),
        todos=db.scalars(select(m.Todo).where(m.Todo.team_id == team_id)),
        attendee_ids=db.scalars(
            select(m.MeetingAttendee.user_id).where(m.MeetingAttendee.meeting_id == meeting.id)
        ),
        ratings=db.scalars(select(m.MeetingRating.rating).where(m.MeetingRating.meeting_id == meeting.id)),
    )
