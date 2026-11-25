from collections.abc import Callable
from dataclasses import dataclass
from typing import Annotated, Literal

from fastapi import Depends
from sqlalchemy import or_, select
from sqlalchemy.orm import Session

from app import models as m
from app.auth import CurrentUser
from app.db import DbSession
from app.errors import ApiError

Level = Literal["read", "write"]


@dataclass(frozen=True)
class TeamAccess:
    team: m.Team
    user: m.User
    can_write: bool


def teams_for(db: Session, user: m.User) -> list[m.Team]:
    query = select(m.Team).where(m.Team.company_id == user.company_id)
    if user.role != "admin":
        query = query.join(m.Membership, m.Membership.team_id == m.Team.id).where(
            m.Membership.user_id == user.id
        )
    return list(db.scalars(query.order_by(m.Team.name)))


def members_of(db: Session, team_id: str) -> list[m.User]:
    query = select(m.User).join(m.Membership).where(m.Membership.team_id == team_id)
    return list(db.scalars(query.order_by(m.User.name)))


def eligible_owners(db: Session, team_id: str) -> list[m.User]:
    in_team = select(m.Membership.user_id).where(m.Membership.team_id == team_id)
    team_company = select(m.Team.company_id).where(m.Team.id == team_id).scalar_subquery()
    query = select(m.User).where(
        m.User.company_id == team_company,
        or_(m.User.role == "admin", (m.User.role == "team_member") & m.User.id.in_(in_team)),
    )
    return list(db.scalars(query.order_by(m.User.name)))


def require(level: Level) -> Callable[..., TeamAccess]:
    def check(team_id: str, user: CurrentUser, db: DbSession) -> TeamAccess:
        team = db.get(m.Team, team_id)
        is_admin = user.role == "admin" and team is not None and team.company_id == user.company_id
        is_member = team is not None and db.get(m.Membership, (user.id, team_id)) is not None
        if team is None or not (is_admin or is_member):
            raise ApiError(404, "team_not_found", "No such team.")
        can_write = is_admin or user.role == "team_member"
        if level == "write" and not can_write:
            raise ApiError(403, "role_forbidden", "Your role can't change data in this team.")
        return TeamAccess(team=team, user=user, can_write=can_write)

    return check


CanRead = Annotated[TeamAccess, Depends(require("read"))]
CanWrite = Annotated[TeamAccess, Depends(require("write"))]
