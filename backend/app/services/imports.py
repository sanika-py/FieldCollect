import hashlib
import os
import re
import uuid
from datetime import datetime, timezone
from typing import Optional

from pymongo.errors import DuplicateKeyError

from app.audit.logger import log_event
from app.core import clock
from app.core.errors import AppError
from app.core.repository import TenantRepo
from app.core.security import Actor
from app.integrations.base import FetchedRecord
from app.integrations.sample_file import FileFormatError, SampleFileAdapter
from app.models.entities import ImportJob, PaymentTransaction
from app.verification.normalize import REQUIRED_FIELDS, normalize_record

MAX_BYTES = 1_048_576
MAX_REPORT_ROWS = 200
KEY_PATTERN = re.compile(r"^[A-Za-z0-9._-]{8,100}$")
JOB_FIELDS = ("id", "source_id", "file_ref", "idempotency_key", "status", "records_total", "records_inserted", "records_duplicate", "records_rejected", "rejected_report", "started_at", "finished_at", "created_at")


def present_job(job: dict, replayed: bool = False) -> dict:
    return {**{k: job.get(k) for k in JOB_FIELDS}, "job_id": job["id"], "source_code": job.get("source_code"), "replayed": replayed}


async def _validate(repo: TenantRepo, source_code: str, filename: str, content: bytes, key: Optional[str]) -> tuple[dict, SampleFileAdapter, list]:
    if not key or not KEY_PATTERN.match(key):
        raise AppError(400, "IDEMPOTENCY_KEY_REQUIRED", "Send an Idempotency-Key header of 8 to 100 letters, digits, dots, dashes or underscores.")
    if not content:
        raise AppError(422, "INVALID_FILE", "The file is empty.")
    if len(content) > MAX_BYTES:
        raise AppError(413, "FILE_TOO_LARGE", f"The file is larger than {MAX_BYTES // 1024} KB.")
    source = await repo.find_one("transaction_sources", {"code": source_code})
    if not source:
        raise AppError(404, "NOT_FOUND", "Source not found.")
    if not source["is_simulated"]:
        raise AppError(422, "SOURCE_NOT_SIMULATED", "Sample files may only be loaded into a simulated source; a real source needs its own adapter.")
    if source["status"] == "DISABLED":
        raise AppError(422, "SOURCE_DISABLED", "This source is disabled.")
    adapter = SampleFileAdapter(source_code, filename, content)
    try:
        rows = adapter.parse()
    except FileFormatError as exc:
        raise AppError(422, "INVALID_FILE", str(exc)) from exc
    if not any(isinstance(r, dict) for r in rows):
        raise AppError(422, "INVALID_FILE", "The file does not contain record objects.")
    first = next(r for r in rows if isinstance(r, dict))
    if filename.lower().endswith(".csv"):
        missing = [f for f in REQUIRED_FIELDS if f not in first]
        if missing:
            raise AppError(422, "INVALID_SCHEMA", f"Missing column(s): {', '.join(missing)}.")
    return source, adapter, rows


async def create_import(db, actor: Actor, source_code: str, filename: str, content: bytes, key: Optional[str]) -> tuple[dict, Optional[list[FetchedRecord]], bool]:
    repo = TenantRepo(db, actor.organization_id)
    source, adapter, rows = await _validate(repo, source_code, filename, content, key)
    digest = hashlib.sha256(content).hexdigest()
    existing = await repo.find_one("import_jobs", {"idempotency_key": key})
    if existing:
        if existing.get("file_sha256") != digest or existing["source_id"] != source["id"]:
            raise AppError(409, "IDEMPOTENCY_CONFLICT", "This Idempotency-Key was already used with a different file or source.")
        return {**existing, "source_code": source_code}, None, True
    now = datetime.now(timezone.utc)
    job = ImportJob(
        id=str(uuid.uuid4()), created_at=now, updated_at=now, organization_id=actor.organization_id, source_id=source["id"], file_ref=os.path.basename(filename)[:120], idempotency_key=key,
        status="QUEUED", records_total=len(rows), records_inserted=0, records_duplicate=0, records_rejected=0, rejected_report=[], started_at=None, finished_at=None, file_sha256=digest,
    ).model_dump()
    try:
        await repo.insert("import_jobs", job)
    except DuplicateKeyError:
        existing = await repo.find_one("import_jobs", {"idempotency_key": key})
        return {**existing, "source_code": source_code}, None, True
    await log_event(db, actor, "FETCH", "IMPORT_CREATED", "import_job", job["id"], None, {"source": source_code, "file": job["file_ref"], "records_total": len(rows), "simulated": True})
    return {**job, "source_code": source_code}, await adapter.fetch(None), False


def _hint(raw) -> str:
    return str(raw.get("txn_ref", ""))[:60] if isinstance(raw, dict) else ""


async def process_import(db, actor: Actor, job_id: str, source: dict, records: list[FetchedRecord]) -> None:
    repo = TenantRepo(db, actor.organization_id)
    await repo.update_one("import_jobs", {"id": job_id}, {"status": "RUNNING", "started_at": datetime.now(timezone.utc)})
    inserted = duplicate = 0
    rejected: list[dict] = []
    rejected_total = 0
    try:
        for row, record in enumerate(records, start=1):
            raw = record.raw
            try:
                if not isinstance(raw, dict):
                    raise ValueError("record is not an object")
                fields = normalize_record(raw)
            except ValueError as exc:
                rejected_total += 1
                if len(rejected) < MAX_REPORT_ROWS:
                    rejected.append({"row": row, "txn_ref": _hint(raw), "reason": str(exc)})
                continue
            now = datetime.now(timezone.utc)
            doc = PaymentTransaction(
                id=str(uuid.uuid4()), created_at=now, updated_at=now, organization_id=actor.organization_id, source_id=source["id"], import_job_id=job_id, ingested_at=clock.now(), raw_payload=raw, **fields,
            ).model_dump()
            try:
                await repo.insert("payment_transactions", doc)
                inserted += 1
            except DuplicateKeyError:
                duplicate += 1
        status = "DONE"
    except Exception as exc:  # noqa: BLE001 - the job must end in a visible state
        status = "FAILED"
        rejected.append({"row": 0, "txn_ref": "", "reason": f"Import stopped: {type(exc).__name__}"})
    await repo.update_one("import_jobs", {"id": job_id}, {"status": status, "records_inserted": inserted, "records_duplicate": duplicate, "records_rejected": rejected_total, "rejected_report": rejected, "finished_at": datetime.now(timezone.utc)})
    await log_event(db, actor, "FETCH", "IMPORT_COMPLETED" if status == "DONE" else "IMPORT_FAILED", "import_job", job_id, None,
                    {"inserted": inserted, "duplicate": duplicate, "rejected": rejected_total, "simulated": True})


async def get_import(db, actor: Actor, job_id: str) -> dict:
    repo = TenantRepo(db, actor.organization_id)
    job = await repo.find_one("import_jobs", {"id": job_id})
    if not job:
        raise AppError(404, "NOT_FOUND", "Import not found.")
    source = await repo.find_one("transaction_sources", {"id": job["source_id"]})
    return present_job({**job, "source_code": source["code"] if source else None})


async def list_imports(db, actor: Actor, limit: int = 50) -> list[dict]:
    repo = TenantRepo(db, actor.organization_id)
    jobs = await repo.find("import_jobs", sort=[("created_at", -1)], limit=limit)
    sources = {s["id"]: s["code"] for s in await repo.find("transaction_sources", limit=200)}
    return [present_job({**j, "source_code": sources.get(j["source_id"])}) for j in jobs]
