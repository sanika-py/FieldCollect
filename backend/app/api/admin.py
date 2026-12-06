from fastapi import APIRouter, Depends

from app.audit.logger import log_event
from app.core import config, database
from app.core.errors import AppError
from app.core.security import Actor, require_roles
from app.schemas.admin import SeedResetResponse
from database.seed.run import reset_demo_data

router = APIRouter(prefix="/api/v1/admin", tags=["admin"])


@router.post("/seed/reset", response_model=SeedResetResponse)
async def seed_reset(actor: Actor = Depends(require_roles("ADMIN"))):
    if not config.DEMO_MODE:
        raise AppError(403, "DEMO_MODE_OFF", "Seed reset is only available in demo mode.")
    counts = await reset_demo_data(database.db)
    await log_event(database.db, actor, "ADMIN", "SEED_RESET", "organization", actor.organization_id, None, {"counts": counts})
    return {"status": "reset", "counts": counts}
