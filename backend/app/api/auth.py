from fastapi import APIRouter, Depends, Request, Response
from pydantic import BaseModel, Field

from app.audit.logger import log_event
from app.core import database
from app.core.errors import AppError
from app.core.security import COOKIE_NAME, Actor, clear_session_cookie, create_token, current_user, decode_token, set_session_cookie
from app.services.user import authenticate, public_user

router = APIRouter(prefix="/api/v1/auth", tags=["auth"])


class LoginRequest(BaseModel):
    email: str = Field(min_length=3, max_length=254)
    password: str = Field(min_length=1, max_length=256)


@router.post("/login")
async def login(body: LoginRequest, response: Response):
    user = await authenticate(database.db, body.email, body.password)
    set_session_cookie(response, create_token(user))
    return {"user": public_user(user)}


@router.post("/logout")
async def logout(request: Request, response: Response):
    claims = decode_token(request.cookies.get(COOKIE_NAME))
    if claims:
        actor = Actor(user_id=claims["sub"], role=claims["role"], organization_id=claims["org"])
        await log_event(database.db, actor, "ACCESS", "LOGOUT", "user", actor.user_id)
    clear_session_cookie(response)
    return {"status": "signed_out"}


@router.get("/session")
async def session(request: Request):
    try:
        actor = await current_user(request)
    except AppError:
        return {"user": None}
    user = await database.db.users.find_one({"organization_id": actor.organization_id, "id": actor.user_id}, {"_id": 0})
    return {"user": public_user(user) if user else None}


@router.get("/me")
async def me(actor: Actor = Depends(current_user)):
    user = await database.db.users.find_one({"organization_id": actor.organization_id, "id": actor.user_id}, {"_id": 0})
    if not user:
        raise AppError(401, "NOT_AUTHENTICATED", "Authentication is required.")
    return {"user": public_user(user)}
