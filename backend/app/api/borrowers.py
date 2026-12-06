from fastapi import APIRouter, Depends, Query

from app.core import database
from app.core.errors import AppError
from app.core.security import Actor, current_user
from app.services import borrowers as service

router = APIRouter(prefix="/api/v1/borrowers", tags=["borrowers"])


@router.get("")
async def list_borrowers(skip: int = Query(0, ge=0), limit: int = Query(50, ge=1, le=100), actor: Actor = Depends(current_user)):
    return {"items": await service.list_borrowers(database.db, actor, skip, limit)}


@router.get("/{borrower_id}")
async def get_borrower(borrower_id: str, actor: Actor = Depends(current_user)):
    borrower = await service.get_borrower(database.db, actor, borrower_id)
    if not borrower:
        raise AppError(404, "NOT_FOUND", "Borrower not found.")
    return borrower
