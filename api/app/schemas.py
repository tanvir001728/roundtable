from datetime import UTC, date, datetime
from decimal import Decimal
from typing import Annotated

from pydantic import BaseModel, ConfigDict, Field, PlainSerializer

from app.rules import Status

UtcDatetime = Annotated[
    datetime,
    PlainSerializer(lambda value: value.astimezone(UTC).isoformat().replace("+00:00", "Z"), return_type=str),
]


class TeamOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    name: str


class UserOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    name: str
    role: str


class MeOut(UserOut):
    teams: list[TeamOut]


class LoginIn(BaseModel):
    user_id: str


class PersonOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    name: str


class TeamDetailOut(TeamOut):
    members: list[UserOut]
    eligible_owners: list[PersonOut]
    can_write: bool


class GoalOut(BaseModel):
    type: str
    value: Decimal | None
    min: Decimal | None
    max: Decimal | None


class CellOut(BaseModel):
    week: date
    value: Decimal | None
    status: Status
    open_issue_id: str | None


class ScorecardRowOut(BaseModel):
    id: str
    name: str
    unit: str
    owner: PersonOut
    goal: GoalOut
    cells: list[CellOut]


class ScorecardOut(BaseModel):
    current_week: date
    weeks: list[date]
    measurables: list[ScorecardRowOut]


class ScoreIn(BaseModel):
    value: Decimal = Field(allow_inf_nan=False)


class SourceOut(BaseModel):
    measurable_id: str
    week_start: date


class IssueOut(BaseModel):
    id: str
    title: str
    owner: PersonOut
    priority: int | None
    created_at: UtcDatetime
    solved_at: UtcDatetime | None
    resolution_note: str | None
    source: SourceOut | None
