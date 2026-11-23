from sqlalchemy import select
from sqlalchemy.orm import Session

from app import models as m


def teams_for(db: Session, user: m.User) -> list[m.Team]:
    query = select(m.Team)
    if user.role != "admin":
        query = query.join(m.Membership, m.Membership.team_id == m.Team.id).where(
            m.Membership.user_id == user.id
        )
    return list(db.scalars(query.order_by(m.Team.name)))
