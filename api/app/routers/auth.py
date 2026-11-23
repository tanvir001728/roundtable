from fastapi import APIRouter, Response
from sqlalchemy import select

from app import models as m
from app.access import teams_for
from app.auth import CurrentUser, clear_session, set_session
from app.db import DbSession
from app.errors import ApiError
from app.schemas import LoginIn, MeOut, TeamOut, UserOut

router = APIRouter(prefix="/api", tags=["auth"])


@router.get("/users", response_model=list[UserOut])
def list_users(db: DbSession) -> list[m.User]:
    return list(db.scalars(select(m.User).order_by(m.User.id)))


@router.post("/auth/login", status_code=204)
def login(body: LoginIn, response: Response, db: DbSession) -> None:
    if db.get(m.User, body.user_id) is None:
        raise ApiError(422, "unknown_user", "No such user.")
    set_session(response, body.user_id)


@router.post("/auth/logout", status_code=204)
def logout(user: CurrentUser, response: Response) -> None:
    clear_session(response)


@router.get("/me", response_model=MeOut)
def me(user: CurrentUser, db: DbSession) -> MeOut:
    teams = [TeamOut.model_validate(team) for team in teams_for(db, user)]
    return MeOut(id=user.id, name=user.name, role=user.role, teams=teams)
