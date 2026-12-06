from datetime import datetime
from typing import Literal, Optional

from fastapi import APIRouter, Depends, Query
from pydantic import BaseModel, ConfigDict, Field, field_validator

from app.core import database
from app.core.errors import AppError
from app.core.security import Actor, require_roles
from app.models.enums import ActivityType, CaseStatus, Priority, RecommendationAction
from app.recovery import service

router = APIRouter(prefix="/api/v1", tags=["recovery"])
STAFF = require_roles("MANAGER", "ADMIN")
FIELD = require_roles("MANAGER", "ADMIN", "AGENT")


def _reason(v: str, n: int = 10) -> str:
    v = v.strip()
    if len(v) < n:
        raise ValueError(f"a written reason of at least {n} characters is required")
    return v


class Strict(BaseModel):
    model_config = ConfigDict(extra="forbid")


class RunBody(Strict):
    borrower_id: Optional[str] = Field(None, max_length=64)


class ApproveBody(Strict):
    note: str = Field("", max_length=1000)


class ReasonBody(Strict):
    reason: str = Field(..., max_length=1000)

    @field_validator("reason")
    @classmethod
    def _check(cls, v: str) -> str:
        return _reason(v)


class OverrideBody(ReasonBody):
    action: RecommendationAction


class CaseBody(Strict):
    loan_id: str = Field(..., max_length=64)
    agent_id: Optional[str] = Field(None, max_length=64)
    priority: Priority = "MEDIUM"
    next_follow_up_at: Optional[datetime] = None


class AssignBody(Strict):
    agent_id: str = Field(..., max_length=64)


class FollowUpBody(Strict):
    next_follow_up_at: datetime


class StatusBody(Strict):
    status: Literal["OPEN", "CLOSED"]


class EscalateBody(ReasonBody):
    pass


class ActivityBody(Strict):
    type: ActivityType
    outcome: str = Field("", max_length=200)
    note: str = Field("", max_length=2000)
    promised_amount: Optional[str] = Field(None, max_length=20)
    promised_date: Optional[str] = Field(None, max_length=10)


@router.post("/recommendations/run")
async def run(body: RunBody, actor: Actor = Depends(FIELD)):
    return await service.run_recommendations(database.db, actor, body.borrower_id)


@router.get("/recommendations")
async def list_recs(action: Optional[RecommendationAction] = None, borrower_id: Optional[str] = Query(None, max_length=64), actor: Actor = Depends(FIELD)):
    return await service.list_recommendations(database.db, actor, action, borrower_id)


@router.post("/recommendations/{rec_id}/approve")
async def approve(rec_id: str, body: ApproveBody, actor: Actor = Depends(STAFF)):
    return await service.decide(database.db, actor, rec_id, "APPROVED", body.note.strip())


@router.post("/recommendations/{rec_id}/reject")
async def reject(rec_id: str, body: ReasonBody, actor: Actor = Depends(STAFF)):
    return await service.decide(database.db, actor, rec_id, "REJECTED", body.reason)


@router.post("/recommendations/{rec_id}/override")
async def override(rec_id: str, body: OverrideBody, actor: Actor = Depends(STAFF)):
    return await service.decide(database.db, actor, rec_id, "OVERRIDDEN", body.reason, body.action)


@router.get("/cases")
async def list_cases(status: Optional[CaseStatus] = None, actor: Actor = Depends(FIELD)):
    return await service.list_cases(database.db, actor, status)


@router.post("/cases", status_code=201)
async def create_case(body: CaseBody, actor: Actor = Depends(STAFF)):
    return await service.create_case(database.db, actor, body.loan_id, body.agent_id, body.priority, body.next_follow_up_at)


@router.get("/cases/{case_id}")
async def get_case(case_id: str, actor: Actor = Depends(FIELD)):
    return await service.get_case(database.db, actor, case_id)


@router.post("/cases/{case_id}/assign")
async def assign(case_id: str, body: AssignBody, actor: Actor = Depends(STAFF)):
    return await service.update_case(database.db, actor, case_id, "CASE_ASSIGNED", {"agent_id": body.agent_id})


@router.post("/cases/{case_id}/follow-up")
async def follow_up(case_id: str, body: FollowUpBody, actor: Actor = Depends(FIELD)):
    return await service.update_case(database.db, actor, case_id, "CASE_FOLLOW_UP_SET", {"next_follow_up_at": body.next_follow_up_at})


@router.post("/cases/{case_id}/status")
async def set_status(case_id: str, body: StatusBody, actor: Actor = Depends(STAFF)):
    return await service.update_case(database.db, actor, case_id, "CASE_STATUS_CHANGED", {"status": body.status})


@router.post("/cases/{case_id}/escalate")
async def escalate(case_id: str, body: EscalateBody, actor: Actor = Depends(FIELD)):
    return await service.update_case(database.db, actor, case_id, "CASE_ESCALATED", {"reason": body.reason})


@router.post("/cases/{case_id}/activities", status_code=201)
async def add_activity(case_id: str, body: ActivityBody, actor: Actor = Depends(FIELD)):
    if body.type == "ESCALATION_REQUEST":
        raise AppError(422, "USE_ESCALATE", "Use the escalate action")
    return await service.add_activity(database.db, actor, case_id, body.type, body.outcome, body.note, body.promised_amount, body.promised_date)
