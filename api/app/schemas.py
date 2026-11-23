from datetime import date
from decimal import Decimal

from pydantic import BaseModel, ConfigDict, Field

from app.rules import Status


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
