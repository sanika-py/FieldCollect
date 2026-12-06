from typing import Literal, Optional

from fastapi import APIRouter, Depends, Query

from app.core import database
from app.core.errors import AppError
from app.core.security import Actor, current_user
from app.models.enums import DpdBucket, LoanStatus, VerificationStatus
from app.services import borrower as service

router = APIRouter(prefix="/api/v1/borrowers", tags=["borrowers"])


@router.get("")
async def list_borrowers(
    q: Optional[str] = Query(None, max_length=100),
    status: Optional[LoanStatus] = None,
    dpd_bucket: Optional[DpdBucket] = None,
    verification: Optional[VerificationStatus] = None,
    agent: Optional[str] = Query(None, max_length=64),
    skip: int = Query(0, ge=0),
    limit: int = Query(50, ge=1, le=100),
    actor: Actor = Depends(current_user),
):
    filters = {"q": q, "status": status, "dpd_bucket": dpd_bucket, "verification": verification, "agent": agent}
    return await service.list_borrowers(database.db, actor, filters, skip, limit)


@router.get("/{borrower_id}")
async def get_borrower(borrower_id: str, actor: Actor = Depends(current_user)):
    payload = await service.get_borrower_360(database.db, actor, borrower_id)
    if not payload:
        raise AppError(404, "NOT_FOUND", "Borrower not found.")
    return payload
