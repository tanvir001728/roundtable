from zoneinfo import ZoneInfo

from sqlalchemy import select
from sqlalchemy.orm import Session

from app import models as m


def company_zone(db: Session) -> ZoneInfo:
    return ZoneInfo(db.scalars(select(m.Company.timezone)).one())
