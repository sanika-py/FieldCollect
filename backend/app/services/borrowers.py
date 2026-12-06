from typing import Optional

from app.core.repository import TenantRepo
from app.core.security import Actor

PUBLIC_FIELDS = {"_id": 0, "id": 1, "borrower_ref": 1, "full_name": 1, "phone_masked": 1, "pan_masked": 1, "aadhaar_masked": 1, "assigned_agent_id": 1, "is_synthetic": 1}


def _scope(actor: Actor) -> dict:
    return {"assigned_agent_id": actor.user_id} if actor.role == "AGENT" else {}


async def list_borrowers(db, actor: Actor, skip: int, limit: int) -> list[dict]:
    repo = TenantRepo(db, actor.organization_id)
    return await repo.find("borrowers", _scope(actor), sort=[("borrower_ref", 1)], skip=skip, limit=limit, projection=PUBLIC_FIELDS)


async def get_borrower(db, actor: Actor, borrower_id: str) -> Optional[dict]:
    repo = TenantRepo(db, actor.organization_id)
    return await repo.find_one("borrowers", {"id": borrower_id, **_scope(actor)}, projection=PUBLIC_FIELDS)
