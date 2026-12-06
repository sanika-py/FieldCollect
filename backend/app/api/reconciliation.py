from typing import Literal, Optional

from fastapi import APIRouter, Depends, Query
from pydantic import BaseModel, ConfigDict, Field, field_validator

from app.core import database
from app.core.security import Actor, require_roles
from app.models.enums import ExceptionStatus, ExceptionType, ReconciliationStatus
from app.services import exceptions as exc_service
from app.services import reconciliation as service

router = APIRouter(prefix="/api/v1", tags=["reconciliation"])
STAFF = require_roles("MANAGER", "ADMIN")


class RunRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    borrower_id: Optional[str] = Field(None, max_length=64)


class AssignRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    assignee_id: str = Field(..., min_length=1, max_length=64)


class ResolveRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    resolution_note: str = Field(..., max_length=2000)
    evidence_refs: list[str] = Field(..., min_length=1, max_length=20)

    @field_validator("resolution_note")
    @classmethod
    def _note(cls, v: str) -> str:
        v = v.strip()
        if len(v) < 5:
            raise ValueError("a resolution note of at least 5 characters is required")
        return v

    @field_validator("evidence_refs")
    @classmethod
    def _evidence(cls, refs: list[str]) -> list[str]:
        cleaned = [r.strip() for r in refs]
        if any(not r or len(r) > 200 for r in cleaned):
            raise ValueError("every evidence reference must be 1 to 200 characters")
        return cleaned


@router.post("/reconciliation/run")
async def run(body: RunRequest, actor: Actor = Depends(STAFF)):
    return await service.run_reconciliation(database.db, actor, body.borrower_id)


@router.get("/reconciliation")
async def list_records(borrower_id: Optional[str] = Query(None, max_length=64), status: Optional[ReconciliationStatus] = None,
                       skip: int = Query(0, ge=0), limit: int = Query(50, ge=1, le=100), actor: Actor = Depends(STAFF)):
    return await service.list_reconciliation(database.db, actor, borrower_id, status, skip, limit)


@router.get("/reconciliation/{record_id}")
async def get_record(record_id: str, actor: Actor = Depends(STAFF)):
    return await service.get_reconciliation(database.db, actor, record_id)


@router.get("/exceptions")
async def list_exceptions(status: Optional[ExceptionStatus] = None, exception_type: Optional[ExceptionType] = Query(None, alias="type"), borrower_id: Optional[str] = Query(None, max_length=64),
                          skip: int = Query(0, ge=0), limit: int = Query(50, ge=1, le=100), actor: Actor = Depends(STAFF)):
    return await exc_service.list_exceptions(database.db, actor, status, exception_type, borrower_id, skip, limit)


@router.get("/exceptions/assignees")
async def assignees(actor: Actor = Depends(STAFF)):
    return {"items": await exc_service.assignees(database.db, actor)}


@router.get("/exceptions/{exception_id}")
async def get_exception(exception_id: str, actor: Actor = Depends(STAFF)):
    return await exc_service.get_exception(database.db, actor, exception_id)


@router.post("/exceptions/{exception_id}/assign")
async def assign(exception_id: str, body: AssignRequest, actor: Actor = Depends(STAFF)):
    return await exc_service.assign(database.db, actor, exception_id, body.assignee_id)


@router.post("/exceptions/{exception_id}/resolve")
async def resolve(exception_id: str, body: ResolveRequest, actor: Actor = Depends(STAFF)):
    return await exc_service.resolve(database.db, actor, exception_id, body.resolution_note, body.evidence_refs)
