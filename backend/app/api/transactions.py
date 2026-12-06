from typing import Optional

from fastapi import APIRouter, BackgroundTasks, Depends, File, Form, Header, Query, UploadFile

from app.core import database
from app.core.security import Actor, current_user, require_roles
from app.services import imports as imports_service
from app.services import transactions as service

router = APIRouter(prefix="/api/v1", tags=["transactions"])
IMPORTERS = require_roles("ADMIN", "MANAGER")


@router.post("/imports", status_code=202)
async def create_import(
    background: BackgroundTasks,
    file: UploadFile = File(...),
    source_code: str = Form(..., max_length=60),
    idempotency_key: Optional[str] = Header(None, alias="Idempotency-Key"),
    actor: Actor = Depends(IMPORTERS),
):
    content = await file.read(imports_service.MAX_BYTES + 1)
    job, records, replayed = await imports_service.create_import(database.db, actor, source_code, file.filename or "upload", content, idempotency_key)
    if records is not None:
        source = {"id": job["source_id"]}
        background.add_task(imports_service.process_import, database.db, actor, job["id"], source, records)
    return imports_service.present_job(job, replayed)


@router.get("/imports")
async def list_imports(actor: Actor = Depends(IMPORTERS)):
    return {"items": await imports_service.list_imports(database.db, actor)}


@router.get("/imports/{job_id}")
async def get_import(job_id: str, actor: Actor = Depends(IMPORTERS)):
    return await imports_service.get_import(database.db, actor, job_id)


@router.get("/transactions")
async def list_transactions(
    borrower_id: Optional[str] = Query(None, max_length=64),
    skip: int = Query(0, ge=0),
    limit: int = Query(50, ge=1, le=100),
    actor: Actor = Depends(current_user),
):
    return await service.list_transactions(database.db, actor, borrower_id, skip, limit)
