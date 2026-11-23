from fastapi import APIRouter
from sqlalchemy import text
from sqlalchemy.exc import OperationalError

from app.db import DbSession
from app.errors import ApiError

router = APIRouter(prefix="/api", tags=["ops"])


@router.get("/health")
def health(db: DbSession) -> dict[str, str]:
    try:
        db.execute(text("SELECT 1"))
    except OperationalError as error:
        raise ApiError(503, "database_unavailable", "The database is unavailable.") from error
    return {"status": "ok"}
