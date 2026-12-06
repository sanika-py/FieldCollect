from datetime import datetime
from typing import Optional

from fastapi import APIRouter, Depends, Query

from app.core import database
from app.core.security import Actor, require_roles
from app.services import dashboard as service

router = APIRouter(prefix="/api/v1", tags=["dashboard"])
STAFF = require_roles("MANAGER", "ADMIN")


@router.get("/dashboard/summary")
async def summary(actor: Actor = Depends(STAFF)):
    return await service.summary(database.db, actor)


@router.get("/audit/filters")
async def filters(actor: Actor = Depends(STAFF)):
    return await service.audit_filters(database.db, actor)


@router.get("/audit")
async def audit(event_type: Optional[str] = Query(None, max_length=64), entity_type: Optional[str] = Query(None, max_length=64), actor_id: Optional[str] = Query(None, max_length=64),
                date_from: Optional[datetime] = None, date_to: Optional[datetime] = None, skip: int = Query(0, ge=0), limit: int = Query(30, ge=1, le=100), actor: Actor = Depends(STAFF)):
    return await service.audit_list(database.db, actor, event_type, entity_type, actor_id, date_from, date_to, skip, limit)
