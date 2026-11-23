from fastapi import APIRouter
from sqlalchemy import select

from app import models as m
from app.access import CanRead
from app.clock import ClockDep
from app.company import company_zone
from app.db import DbSession
from app.rules import rock_progress, rock_status
from app.schemas import MilestoneOut, PersonOut, RockOut
from app.timeutil import local_day, quarter_of

router = APIRouter(prefix="/api/teams/{team_id}/rocks", tags=["rocks"])


@router.get("", response_model=list[RockOut])
def list_rocks(access: CanRead, db: DbSession, clock: ClockDep) -> list[RockOut]:
    today = local_day(clock.now(), company_zone(db))
    rocks = sorted(
        db.scalars(
            select(m.Rock).where(m.Rock.team_id == access.team.id, m.Rock.quarter == quarter_of(today))
        ),
        key=lambda r: r.id,
    )
    owners = {u.id: u for u in db.scalars(select(m.User).where(m.User.id.in_({r.owner_id for r in rocks})))}
    result = []
    for rock in rocks:
        milestones = sorted(
            db.scalars(select(m.Milestone).where(m.Milestone.rock_id == rock.id)),
            key=lambda x: (x.due_date, x.id),
        )
        result.append(
            RockOut(
                id=rock.id,
                title=rock.title,
                owner=PersonOut.model_validate(owners[rock.owner_id]),
                quarter=rock.quarter,
                status=rock_status(rock.seeded_status, milestones, today),
                progress_percent=rock_progress(rock.seeded_status, milestones),
                milestones=[MilestoneOut.model_validate(x) for x in milestones],
            )
        )
    return result
