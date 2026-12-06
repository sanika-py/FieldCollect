import uuid
from datetime import datetime, timezone
from typing import Any, Optional

from app.core.security import Actor
from app.models.entities import AuditLog

STAGES = ("FETCH", "CONSOLIDATE", "VERIFY", "RECONCILE", "ASSESS", "RECOMMEND", "ACT", "MONITOR", "ACCESS", "ADMIN")

__all__ = ["Actor", "STAGES", "log_event"]


async def log_event(
    db,
    actor: Actor,
    stage: str,
    event_type: str,
    entity_type: str,
    entity_id: str,
    before: Optional[dict[str, Any]] = None,
    after: Optional[dict[str, Any]] = None,
) -> dict:
    if stage not in STAGES:
        raise ValueError(f"unknown audit stage: {stage}")
    if not event_type or not entity_type or not entity_id:
        raise ValueError("event_type, entity_type and entity_id are required")
    now = datetime.now(timezone.utc)
    event = AuditLog(
        id=str(uuid.uuid4()),
        created_at=now,
        updated_at=now,
        organization_id=actor.organization_id,
        actor={"user_id": actor.user_id, "role": actor.role},
        event_type=event_type,
        entity_type=entity_type,
        entity_id=entity_id,
        stage=stage,
        before=before,
        after=after,
        at=now,
    ).model_dump()
    await db.audit_logs.insert_one(dict(event))
    return event
