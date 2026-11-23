from pydantic import BaseModel, ConfigDict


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
