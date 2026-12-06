from datetime import datetime, timezone
from typing import Any, get_args

from app.core.money import rupees_to_paise
from app.models.enums import PaymentMode, TxnSourceStatus

REQUIRED_FIELDS = ("txn_ref", "loan_ref", "borrower_ref", "amount", "mode", "status", "txn_at")


def _text(raw: dict, field: str) -> str:
    value = raw.get(field)
    if value is None or isinstance(value, (bool, dict, list)):
        raise ValueError(f"missing or invalid field: {field}")
    text = str(value).strip()
    if not text:
        raise ValueError(f"missing field: {field}")
    return text


def _amount_paise(value: Any) -> int:
    if isinstance(value, bool) or isinstance(value, float):
        raise ValueError("amount must be text such as 8500.00, not a floating-point number")
    try:
        paise = rupees_to_paise(str(value).strip())
    except (ValueError, TypeError) as exc:
        raise ValueError(f"invalid amount: {exc}") from exc
    return paise


def _utc(value: str) -> datetime:
    try:
        parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError as exc:
        raise ValueError(f"invalid timestamp: {value!r}") from exc
    if parsed.tzinfo is None:
        raise ValueError("timestamp has no timezone offset (use e.g. 2026-12-04T09:30:00+05:30)")
    return parsed.astimezone(timezone.utc)


def normalize_record(raw: dict) -> dict:
    """Trim, uppercase the UTR, amount to integer paise via Decimal, timestamp to UTC. Raises ValueError with a reason."""
    _text(raw, "amount")
    mode, status = _text(raw, "mode").upper(), _text(raw, "status").upper()
    if mode not in get_args(PaymentMode):
        raise ValueError(f"unknown payment mode: {mode}")
    if status not in get_args(TxnSourceStatus):
        raise ValueError(f"unknown source status: {status}")
    return {
        "txn_ref": _text(raw, "txn_ref").upper(),
        "loan_ref_reported": _text(raw, "loan_ref").upper(),
        "borrower_ref_reported": _text(raw, "borrower_ref").upper(),
        "amount_paise": _amount_paise(raw.get("amount")),
        "mode": mode,
        "source_status": status,
        "txn_at": _utc(_text(raw, "txn_at")),
    }
