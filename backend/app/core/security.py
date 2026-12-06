from dataclasses import dataclass

from fastapi import Depends

from app.core.errors import AppError


@dataclass(frozen=True)
class Actor:
    user_id: str
    role: str
    organization_id: str


async def current_user() -> Actor:
    # No session mechanism exists until Step 4; every protected route answers 401 until then.
    raise AppError(401, "NOT_AUTHENTICATED", "Authentication is required.")


def require_roles(*roles: str):
    async def guard(actor: Actor = Depends(current_user)) -> Actor:
        if actor.role not in roles:
            raise AppError(403, "FORBIDDEN", "Your role may not perform this action.")
        return actor

    return guard
