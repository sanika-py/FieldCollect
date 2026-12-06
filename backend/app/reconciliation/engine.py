from datetime import datetime
from typing import Optional

from app.core.money import paise_to_inr_display as inr
from app.reconciliation.matcher import find_match

ENGINE_VERSION = "recon-v1"


def _canonical_key(t: dict, code: str):
    return (t["txn_at"], t["ingested_at"], code, t["id"])


def _source_problem(source: Optional[dict], now: datetime, freshness_hours: int) -> Optional[str]:
    if source is None or source["status"] in ("DOWN", "DISABLED"):
        return "SOURCE_UNAVAILABLE"
    last = source["last_sync_at"]
    if last is None or int((now - last).total_seconds()) > freshness_hours * 3600:
        return "STALE_SOURCE"
    return None


def _allocation(loan: dict, matched_amount: Optional[int], rules: Optional[dict]) -> str:
    if not rules or not rules.get("mode"):
        return "PROVISIONAL"
    if matched_amount is None:
        return "UNKNOWN"
    if rules.get("mode") == "EMI_MULTIPLES":
        return "ALLOCATED" if loan["emi_paise"] > 0 and matched_amount % loan["emi_paise"] == 0 else "UNKNOWN"
    return "UNKNOWN"


def _grouped(n: int) -> str:
    digits = str(abs(n))
    head, tail = digits[:-3], digits[-3:]
    parts = []
    while len(head) > 2:
        parts.insert(0, head[-2:])
        head = head[:-2]
    return ",".join(([head] if head else []) + parts + [tail]) if len(digits) > 3 else digits


def _exc(kind: str, summary: str, diff: Optional[int], src: Optional[int], led: Optional[int], entry_id: Optional[str]) -> dict:
    return {"type": kind, "summary": summary, "diff_paise": diff, "source_amount_paise": src, "ledger_amount_paise": led, "fingerprint": f"{kind}|{diff}|{entry_id or ''}|{src}"}


def reconcile_loan(loan: dict, txns: list[dict], entries: list[dict], sources: dict[str, dict], dup_groups: dict[str, list[dict]],
                   now: datetime, freshness_hours: int, rules: Optional[dict]) -> list[dict]:
    """Pure: one result per payment with the reconciliation fields and the exceptions it raises."""
    code = lambda t: sources[t["source_id"]]["code"] if t["source_id"] in sources else ""  # noqa: E731
    reserved = {e["id"] for e in entries if any(e["utr"].strip().upper() == t["txn_ref"] for t in txns)}
    ordered = sorted(txns, key=lambda t: (not any(e["utr"].strip().upper() == t["txn_ref"] for e in entries), *_canonical_key(t, code(t))))
    balance_diff = loan["source_reported_balance_paise"] - loan["ledger_balance_paise"]
    claimed: set[str] = set()
    results = []
    for t in ordered:
        source = sources.get(t["source_id"])
        group = dup_groups.get(t["txn_ref"], [t])
        is_copy = len(group) > 1 and min(group, key=lambda g: _canonical_key(g, sources[g["source_id"]]["code"] if g["source_id"] in sources else "")) ["id"] != t["id"]
        match = find_match(t, entries, claimed, reserved)
        entry = match["entry"]
        if entry and not match["claimed_by_other"]:
            claimed.add(entry["id"])
        effective = t["amount_paise"] if t["source_status"] in ("SUCCESS", "PENDING") else 0
        ledger_amount = entry["amount_paise"] if entry else None
        fee = (rules or {}).get("fee_paise")
        exceptions, notes, diff, status = [], [match["note"]], 0, "MATCHED"
        label = f"Payment {t['txn_ref']} of {inr(t['amount_paise'])}"
        if is_copy:
            status = "MISMATCH"
            notes.append("Another payment record already uses this reference; this copy is not counted again.")
            exceptions.append(_exc("DUPLICATE_REFERENCE", f"{label} repeats a reference already used by another payment record. Only one payment is counted; this copy needs review.", 0, t["amount_paise"], ledger_amount, entry and entry["id"]))
        elif entry is None:
            if t["source_status"] == "PENDING":
                status = "NOT_IN_LEDGER"
                notes.append("The source still reports this payment as pending, so reconciliation is deferred.")
            elif effective == 0:
                notes.append(f"The source reports the payment as {t['source_status'].lower()} and the ledger has no entry; they agree that nothing was collected.")
            else:
                status, diff = "NOT_IN_LEDGER", effective
                exceptions.append(_exc("PAYMENT_NOT_IN_LEDGER", f"{label} is reported by the payment source but has no lender-ledger entry.", diff, effective, None, None))
        else:
            diff = effective - ledger_amount
            if diff != 0 and fee and diff == fee:
                notes.append(f"The difference of {inr(diff)} equals the lender's configured fee.")
                diff = 0
            if diff != 0:
                status = "MISMATCH"
                why = "The source reports it as reversed or failed but the ledger holds it as paid." if effective == 0 else f"Source reports {inr(effective)}, ledger holds {inr(ledger_amount)}."
                exceptions.append(_exc("AMOUNT_DIFFERENCE", f"{label}: amounts differ by {inr(abs(diff))} ({_grouped(diff)} paise). {why}", diff, effective, ledger_amount, entry["id"]))
        problem = _source_problem(source, now, freshness_hours)
        if problem:
            exceptions.append(_exc(problem, f"{label}: " + ("the payment source is unavailable or unregistered." if problem == "SOURCE_UNAVAILABLE" else f"the payment source was last synced more than {freshness_hours} hours ago."), None, t["amount_paise"], ledger_amount, entry and entry["id"]))
        allocation = _allocation(loan, ledger_amount if status == "MATCHED" and entry else None, rules)
        if rules and rules.get("mode") and entry and status == "MATCHED" and allocation == "UNKNOWN":
            exceptions.append(_exc("ALLOCATION_UNKNOWN", f"{label} matches the ledger but the lender's allocation rule cannot split it between principal, interest and fees.", 0, effective, ledger_amount, entry["id"]))
        results.append({
            "txn": t, "exceptions": exceptions, "entry": entry, "balance_diff_paise": balance_diff,
            "record": {"txn_id": t["id"], "loan_id": loan["id"], "ledger_entry_found": bool(entry), "ledger_amount_paise": ledger_amount, "diff_paise": diff, "allocation": allocation, "status": status,
                       "notes": " ".join(notes), "match_type": match["match_type"], "match_confidence": match["confidence"], "ledger_entry_id": entry["id"] if entry else None, "source_amount_paise": effective,
                       "details": {"engine": ENGINE_VERSION, "source_status": t["source_status"], "duplicate_copy": is_copy, "balance": {"source_reported_paise": loan["source_reported_balance_paise"], "lender_confirmed_paise": loan["ledger_balance_paise"], "difference_paise": balance_diff, "ledger_synced_at": loan.get("ledger_synced_at")}}},
        })
    state = "CONFIRMED" if results and all(r["record"]["allocation"] == "ALLOCATED" and r["record"]["status"] == "MATCHED" for r in results) and balance_diff == 0 else "PROVISIONAL"
    for r in results:
        r["record"]["details"]["balance_state"] = state
    return results
