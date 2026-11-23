from fastapi import APIRouter

from app import models as m
from app.access import CanRead, eligible_owners, members_of, teams_for
from app.auth import CurrentUser
from app.db import DbSession
from app.schemas import PersonOut, TeamDetailOut, TeamOut, UserOut

router = APIRouter(prefix="/api", tags=["teams"])


@router.get("/teams", response_model=list[TeamOut])
def list_teams(user: CurrentUser, db: DbSession) -> list[m.Team]:
    return teams_for(db, user)


@router.get("/teams/{team_id}", response_model=TeamDetailOut)
def get_team(access: CanRead, db: DbSession) -> TeamDetailOut:
    team = access.team
    return TeamDetailOut(
        id=team.id,
        name=team.name,
        members=[UserOut.model_validate(user) for user in members_of(db, team.id)],
        eligible_owners=[PersonOut.model_validate(user) for user in eligible_owners(db, team.id)],
        can_write=access.can_write,
    )
