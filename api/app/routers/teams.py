from fastapi import APIRouter
from sqlalchemy import select

from app.db import DbSession
from app.models import Team
from app.schemas import TeamOut

router = APIRouter(prefix="/api", tags=["teams"])


@router.get("/teams", response_model=list[TeamOut])
def list_teams(db: DbSession) -> list[Team]:
    return list(db.scalars(select(Team).order_by(Team.name)))
