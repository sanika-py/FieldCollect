import re
from dataclasses import dataclass, field
from datetime import datetime, timedelta
from typing import Optional

RULE_VERSION = "verify-v1"
MAX_AMOUNT_PAISE = 1_000_000_000  # Rs 1 crore
MAX_AGE_DAYS = 730
FUTURE_TOLERANCE_MINUTES = 5
SIMILAR_WINDOW_HOURS = 24

UTR_FORMATS = {
    "UPI": (re.compile(r"^\d{12}$"), "12 digits"),
    "IMPS": (re.compile(r"^\d{12}$"), "12 digits"),
    "NACH": (re.compile(r"^NACH\d{11}$"), "NACH followed by 11 digits"),
    "NEFT": (re.compile(r"^[A-Z]{4}[A-Z0-9]{12}$"), "16 characters: 4 letters then 12 letters or digits"),
    "CASH_AT_BRANCH": (re.compile(r"^[A-Z0-9]{6,20}$"), "6 to 20 letters or digits"),
}


@dataclass
class Context:
    txn: dict
    source: Optional[dict]
    loan: Optional[dict]
    borrower: Optional[dict]
    others: list[dict] = field(default_factory=list)
    now: Optional[datetime] = None
    freshness_hours: int = 24


def _check(name: str, passed: bool, detail: str) -> dict:
    return {"name": name, "passed": passed, "detail": detail}


def find_duplicates(txn: dict, others: list[dict]) -> dict:
    exact = [o for o in others if o["id"] != txn["id"] and o["txn_ref"] == txn["txn_ref"]]
    window = timedelta(hours=SIMILAR_WINDOW_HOURS)
    similar = [
        o for o in others
        if o["id"] != txn["id"] and o["txn_ref"] != txn["txn_ref"] and o["loan_ref_reported"] == txn["loan_ref_reported"]
        and o["amount_paise"] == txn["amount_paise"] and abs(o["txn_at"] - txn["txn_at"]) <= window
    ]
    return {"exact": exact, "similar": similar}


def utr_format(c: Context) -> dict:
    rule = UTR_FORMATS.get(c.txn["mode"])
    if not rule:
        return _check("utr_format", False, f"No reference format is defined for mode {c.txn['mode']}.")
    ok = bool(rule[0].match(c.txn["txn_ref"]))
    return _check("utr_format", ok, f"{c.txn['mode']} reference {c.txn['txn_ref']!r} " + ("matches" if ok else "does not match") + f" the expected format ({rule[1]}).")


def source_registered_active(c: Context) -> dict:
    if not c.source:
        return _check("source_registered_active", False, "The payment source is not registered for this organisation.")
    if c.source["status"] == "DISABLED":
        return _check("source_registered_active", False, f"Source {c.source['code']} is registered but disabled.")
    return _check("source_registered_active", True, f"Source {c.source['code']} is registered and enabled.")


def source_status(c: Context) -> dict:
    state = c.txn["source_status"]
    if state == "SUCCESS":
        return _check("source_status", True, "The source reports the payment as successful.")
    meaning = {"PENDING": "is still pending", "FAILED": "reports the payment as failed", "REVERSED": "reports the payment as reversed"}[state]
    return _check("source_status", False, f"The source {meaning}.")


def duplicate_check(c: Context) -> dict:
    found = find_duplicates(c.txn, c.others)
    if found["exact"]:
        return _check("duplicate_check", False, f"The reference {c.txn['txn_ref']} also appears on {len(found['exact'])} other record(s) (duplicate reference).")
    if found["similar"]:
        return _check("duplicate_check", False, f"{len(found['similar'])} other payment(s) with the same loan and amount arrived within {SIMILAR_WINDOW_HOURS} hours under a different reference; a person must confirm.")
    return _check("duplicate_check", True, "No other record shares this reference or looks like a repeat payment.")


def loan_borrower_match(c: Context) -> dict:
    if not c.loan:
        return _check("loan_borrower_match", False, f"Loan {c.txn['loan_ref_reported']} does not exist for this organisation.")
    if not c.borrower or c.borrower["borrower_ref"] != c.txn["borrower_ref_reported"]:
        return _check("loan_borrower_match", False, f"Loan {c.loan['loan_ref']} does not belong to borrower {c.txn['borrower_ref_reported']}.")
    return _check("loan_borrower_match", True, f"Loan {c.loan['loan_ref']} belongs to borrower {c.borrower['borrower_ref']}.")


def freshness(c: Context) -> dict:
    last = c.source["last_sync_at"] if c.source else None
    if last is None:
        return _check("freshness", False, "The source has never been synced.")
    age_seconds = int((c.now - last).total_seconds())
    detail = f"Source last synced {age_seconds // 3600} h ago (limit {c.freshness_hours} h)."
    return _check("freshness", age_seconds <= c.freshness_hours * 3600, detail)


def evidence_sufficiency(c: Context) -> dict:
    missing = [name for name, value in (("reference", c.txn.get("txn_ref")), ("source status", c.txn.get("source_status")), ("timestamp", c.txn.get("txn_at")), ("amount", c.txn.get("amount_paise")), ("source", c.txn.get("source_id"))) if value in (None, "")]
    return _check("evidence_sufficiency", not missing, "Reference, status, amount and timestamp are all present." if not missing else f"Missing evidence: {', '.join(missing)}.")


def amount_sanity(c: Context) -> dict:
    amount = c.txn["amount_paise"]
    if amount <= 0:
        return _check("amount_sanity", False, "The amount is zero or negative.")
    if amount > MAX_AMOUNT_PAISE:
        return _check("amount_sanity", False, "The amount is above the Rs 1 crore sanity limit.")
    if c.loan and amount > c.loan["principal_paise"]:
        return _check("amount_sanity", False, "The amount is larger than the whole loan principal.")
    return _check("amount_sanity", True, "The amount is positive and within sanity limits.")


def timestamp_sanity(c: Context) -> dict:
    at = c.txn["txn_at"]
    if at > c.now + timedelta(minutes=FUTURE_TOLERANCE_MINUTES):
        return _check("timestamp_sanity", False, "The payment timestamp is in the future.")
    if at < c.now - timedelta(days=MAX_AGE_DAYS):
        return _check("timestamp_sanity", False, f"The payment timestamp is more than {MAX_AGE_DAYS} days old.")
    return _check("timestamp_sanity", True, "The payment timestamp is not in the future and not unreasonably old.")


def source_availability(c: Context) -> dict:
    if not c.source:
        return _check("source_availability", False, "The source is unknown, so its availability cannot be confirmed.")
    if c.source["status"] == "DOWN":
        return _check("source_availability", False, f"Source {c.source['code']} is reported down.")
    return _check("source_availability", c.source["status"] == "ACTIVE", f"Source {c.source['code']} is {c.source['status'].lower()}.")


CHECKS = (utr_format, source_registered_active, source_status, duplicate_check, loan_borrower_match, freshness, evidence_sufficiency, amount_sanity, timestamp_sanity, source_availability)
