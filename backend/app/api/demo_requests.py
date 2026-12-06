import uuid
from datetime import datetime, timedelta, timezone
from html import escape

from fastapi import APIRouter, Depends, Request

from app.core import config, database
from app.core.errors import AppError
from app.core.security import Actor, require_roles
from app.integrations.email import EmailUnavailable, send_email
from app.schemas.demo_requests import DemoRequestAck, DemoRequestIn, DemoRequestOut

router = APIRouter(prefix="/api/v1/demo-requests", tags=["demo-requests"])

COLLECTION = "demo_requests"
MAX_PER_HOUR = 5
MAX_TOTAL_PER_HOUR = 50
ROLE_LABELS = {
    "LENDING_OPERATIONS": "Lending operations",
    "COLLECTIONS_MANAGER": "Collections manager",
    "FIELD_RECOVERY": "Field recovery",
    "OTHER": "Other",
}


def _client_ip(request: Request) -> str:
    forwarded = request.headers.get("x-forwarded-for", "")
    return forwarded.split(",")[-1].strip() or (request.client.host if request.client else "unknown")


def _notification_html(doc: dict) -> str:
    rows = [("Name", doc["name"]), ("Work email", doc["email"]), ("Organisation", doc["organization"]),
            ("Role", ROLE_LABELS[doc["role"]]), ("Message", doc.get("message") or "None")]
    cells = "".join(
        f'<tr><td style="padding:6px 12px 6px 0;color:#6b6b6b;vertical-align:top">{escape(k)}</td>'
        f'<td style="padding:6px 0;color:#151515">{escape(v)}</td></tr>' for k, v in rows
    )
    return (
        '<table role="presentation" width="100%"><tr><td style="padding:24px;font-family:Arial,sans-serif;font-size:14px">'
        '<p style="font-size:18px;color:#151515;margin:0 0 12px">New demo request</p>'
        '<p style="color:#151515;margin:0 0 16px">Someone asked for a FieldCollect walkthrough from the landing page.</p>'
        f'<table role="presentation">{cells}</table>'
        '<p style="color:#6b6b6b;margin:16px 0 0">Reply to this email to answer them directly.</p>'
        f'<p style="font-size:12px;color:#888;margin:16px 0 0">Sent by {escape(config.EMAIL_FROM_NAME)}.</p>'
        '</td></tr></table>'
    )


@router.post("", response_model=DemoRequestAck, status_code=201)
async def create_demo_request(body: DemoRequestIn, request: Request):
    if not body.consent:
        raise AppError(422, "CONSENT_REQUIRED", "Please accept the privacy policy to send your request.")
    request_id = str(uuid.uuid4())
    if body.website:
        return {"status": "received", "id": request_id}
    ip = _client_ip(request)
    since = (datetime.now(timezone.utc) - timedelta(hours=1)).isoformat()
    recent = {"created_at": {"$gte": since}}
    if (await database.db[COLLECTION].count_documents({**recent, "ip": ip}) >= MAX_PER_HOUR
            or await database.db[COLLECTION].count_documents(recent) >= MAX_TOTAL_PER_HOUR):
        raise AppError(429, "TOO_MANY_REQUESTS", "Too many requests from this network. Please try again later.")
    doc = {
        "id": request_id, "name": body.name, "email": str(body.email).lower(), "organization": body.organization,
        "role": body.role, "message": body.message or None, "ip": ip,
        "email_status": "PENDING", "created_at": datetime.now(timezone.utc).isoformat(),
    }
    await database.db[COLLECTION].insert_one(doc)
    try:
        await send_email(to=config.DEMO_REQUEST_NOTIFY_EMAIL, subject=f"New FieldCollect demo request: {body.organization}",
                         html=_notification_html(doc), reply_to=doc["email"])
        status = "SENT"
    except (EmailUnavailable, ValueError):
        status = "FAILED"
    await database.db[COLLECTION].update_one({"id": request_id}, {"$set": {"email_status": status}})
    return {"status": "received", "id": request_id}


@router.get("", response_model=list[DemoRequestOut])
async def list_demo_requests(_: Actor = Depends(require_roles("ADMIN"))):
    docs = await database.db[COLLECTION].find({}, {"_id": 0, "ip": 0}).sort("created_at", -1).to_list(200)
    return [DemoRequestOut(**d) for d in docs]
