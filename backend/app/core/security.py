from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from typing import Optional

import bcrypt
import jwt
from fastapi import Depends, Request, Response

from app.core import config, database
from app.core.errors import AppError

COOKIE_NAME = "fc_session"
_ALGORITHM = "HS256"
_dummy_hash: Optional[str] = None


@dataclass(frozen=True)
class Actor:
    user_id: str
    role: str
    organization_id: str


def hash_password(password: str) -> str:
    return bcrypt.hashpw(password.encode(), bcrypt.gensalt()).decode()


def verify_password(password: str, password_hash: str) -> bool:
    try:
        return bcrypt.checkpw(password.encode(), password_hash.encode())
    except ValueError:
        return False


def dummy_hash() -> str:
    global _dummy_hash
    if _dummy_hash is None:
        _dummy_hash = hash_password("not-a-real-password")
    return _dummy_hash


def create_token(user: dict) -> str:
    now = datetime.now(timezone.utc)
    claims = {"sub": user["id"], "org": user["organization_id"], "role": user["role"], "iat": now, "exp": now + timedelta(hours=config.SESSION_HOURS)}
    return jwt.encode(claims, config.JWT_SECRET, algorithm=_ALGORITHM)


def decode_token(token: Optional[str]) -> Optional[dict]:
    if not token:
        return None
    try:
        return jwt.decode(token, config.JWT_SECRET, algorithms=[_ALGORITHM], options={"require": ["exp", "sub", "org", "role"]})
    except jwt.PyJWTError:
        return None


def set_session_cookie(response: Response, token: str) -> None:
    response.set_cookie(COOKIE_NAME, token, max_age=config.SESSION_HOURS * 3600, httponly=True, secure=config.COOKIE_SECURE, samesite="lax", path="/")


def clear_session_cookie(response: Response) -> None:
    response.delete_cookie(COOKIE_NAME, path="/", httponly=True, secure=config.COOKIE_SECURE, samesite="lax")


async def current_user(request: Request) -> Actor:
    claims = decode_token(request.cookies.get(COOKIE_NAME))
    if not claims:
        raise AppError(401, "NOT_AUTHENTICATED", "Authentication is required.")
    user = await database.db.users.find_one({"organization_id": claims["org"], "id": claims["sub"], "active": True}, {"_id": 0, "id": 1, "role": 1, "organization_id": 1})
    if not user:
        raise AppError(401, "NOT_AUTHENTICATED", "Authentication is required.")
    return Actor(user_id=user["id"], role=user["role"], organization_id=user["organization_id"])


def require_roles(*roles: str):
    async def guard(actor: Actor = Depends(current_user)) -> Actor:
        if actor.role not in roles:
            raise AppError(403, "FORBIDDEN", "Your role may not perform this action.")
        return actor

    return guard
