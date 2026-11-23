from fastapi import APIRouter

from app import models as m
from app.access import teams_for
from app.auth import CurrentUser
from app.db import DbSession
from app.schemas import TeamOut

router = APIRouter(prefix="/api", tags=["teams"])


@router.get("/teams", response_model=list[TeamOut])
def list_teams(user: CurrentUser, db: DbSession) -> list[m.Team]:
    return teams_for(db, user)
