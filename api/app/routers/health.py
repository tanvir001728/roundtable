from fastapi import APIRouter, HTTPException
from sqlalchemy import text
from sqlalchemy.exc import OperationalError

from app.db import DbSession

router = APIRouter(prefix="/api", tags=["ops"])


@router.get("/health")
def health(db: DbSession) -> dict[str, str]:
    try:
        db.execute(text("SELECT 1"))
    except OperationalError as error:
        raise HTTPException(status_code=503, detail="database unavailable") from error
    return {"status": "ok"}
