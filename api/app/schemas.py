from datetime import UTC, date, datetime
from decimal import Decimal
from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, Field, PlainSerializer, StringConstraints

from app.rules import Status

Title = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=200)]
Note = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=2000)]
Priority = Annotated[int, Field(ge=1, le=5)]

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
    version: int | None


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
    version: int | None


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
    version: int


class IssueIn(BaseModel):
    title: Title
    priority: Priority | None = None


class PriorityIn(BaseModel):
    priority: Priority | None
    version: int


class SolveIn(BaseModel):
    resolution_note: Note


class TodoIn(BaseModel):
    title: Title
    owner_id: str


class TodoOut(BaseModel):
    id: str
    title: str
    owner: PersonOut
    due_date: date
    created_at: UtcDatetime
    done_at: UtcDatetime | None
    source_issue_id: str | None
    overdue: bool


class CompletionOut(BaseModel):
    due: int
    done: int
    rate_percent: int
    meets_target: bool


class WeekCompletionOut(BaseModel):
    week: date
    completion: CompletionOut | None


class TodoListOut(BaseModel):
    todos: list[TodoOut]
    last_closed_week: WeekCompletionOut


class MilestoneOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    title: str
    due_date: date
    done: bool


class RockOut(BaseModel):
    id: str
    title: str
    owner: PersonOut
    quarter: str
    status: str
    progress_percent: int
    milestones: list[MilestoneOut]


Section = Literal["scorecard", "ids", "conclude"]


class RatingOut(BaseModel):
    user_id: str
    rating: int


class MeetingStateOut(BaseModel):
    id: str
    team_id: str
    facilitator: PersonOut
    section: Section | None
    section_started_at: UtcDatetime | None
    section_minutes: dict[str, int]
    started_at: UtcDatetime
    ended_at: UtcDatetime | None
    attendees: list[UserOut]
    ratings: list[RatingOut]
    average_rating: Decimal | None
    server_time: UtcDatetime


class AdvanceIn(BaseModel):
    from_section: Section


class RatingIn(BaseModel):
    rating: Annotated[int, Field(ge=1, le=10)]
