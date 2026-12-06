from fastapi import APIRouter, Depends

from app.core import database
from app.core.errors import AppError
from app.core.security import Actor, current_user
from app.services import loan as service

router = APIRouter(prefix="/api/v1/loans", tags=["loans"])


@router.get("/{loan_id}")
async def get_loan(loan_id: str, actor: Actor = Depends(current_user)):
    loan = await service.get_loan(database.db, actor, loan_id)
    if not loan:
        raise AppError(404, "NOT_FOUND", "Loan not found.")
    return loan
