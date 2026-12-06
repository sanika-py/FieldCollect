from typing import Optional

from fastapi import APIRouter, Depends
from pydantic import BaseModel, ConfigDict, Field

from app.core import database
from app.core.security import Actor, current_user, require_roles
from app.services import transactions as service

router = APIRouter(prefix="/api/v1", tags=["verification"])


class RunRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    borrower_id: Optional[str] = Field(None, max_length=64)
    txn_ids: Optional[list[str]] = Field(None, min_length=1, max_length=50)


@router.post("/verification/run")
async def run_verification(body: RunRequest, actor: Actor = Depends(require_roles("MANAGER", "AGENT"))):
    return await service.run_verification(database.db, actor, body.borrower_id, body.txn_ids)


@router.get("/verification/{verification_id}")
async def get_verification(verification_id: str, actor: Actor = Depends(current_user)):
    return await service.get_verification(database.db, actor, verification_id)


@router.get("/borrowers/{borrower_id}/verification")
async def borrower_verification(borrower_id: str, actor: Actor = Depends(current_user)):
    return await service.borrower_verification(database.db, actor, borrower_id)
