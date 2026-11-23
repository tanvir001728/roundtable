import hashlib
import hmac
from typing import Annotated

from fastapi import Cookie, Depends, Response

from app import models as m
from app.config import get_settings
from app.db import DbSession
from app.errors import ApiError

SESSION_COOKIE = "roundtable_session"


def _signature(user_id: str) -> str:
    key = get_settings().session_secret.encode()
    return hmac.new(key, user_id.encode(), hashlib.sha256).hexdigest()


def session_token(user_id: str) -> str:
    return f"{user_id}.{_signature(user_id)}"


def user_id_from(token: str) -> str | None:
    user_id, _, signature = token.rpartition(".")
    if user_id and hmac.compare_digest(signature, _signature(user_id)):
        return user_id
    return None


def set_session(response: Response, user_id: str) -> None:
    response.set_cookie(SESSION_COOKIE, session_token(user_id), httponly=True, samesite="lax", path="/")


def clear_session(response: Response) -> None:
    response.delete_cookie(SESSION_COOKIE, path="/")


def current_user(db: DbSession, roundtable_session: Annotated[str | None, Cookie()] = None) -> m.User:
    user_id = user_id_from(roundtable_session) if roundtable_session else None
    user = db.get(m.User, user_id) if user_id else None
    if user is None:
        raise ApiError(401, "not_signed_in", "Sign in first.")
    return user


CurrentUser = Annotated[m.User, Depends(current_user)]
