from datetime import timedelta
FUZZY_WINDOW = timedelta(days=1)


def find_match(txn: dict, entries: list[dict], claimed: set[str], reserved: set[str]) -> dict:
    """Ledger entry for a payment: by UTR (EXACT), else a single unclaimed entry of the same amount posted within one day (FUZZY), else NONE."""
    by_utr = [e for e in entries if e["utr"].strip().upper() == txn["txn_ref"]]
    if by_utr:
        entry = by_utr[0]
        return {"entry": entry, "match_type": "UTR", "confidence": "EXACT", "claimed_by_other": entry["id"] in claimed, "note": f"Ledger entry {entry['ledger_ref']} carries the same UTR."}
    near = [
        e for e in entries
        if e["id"] not in claimed and e["id"] not in reserved and e["amount_paise"] == txn["amount_paise"] and abs(e["posted_at"] - txn["txn_at"]) <= FUZZY_WINDOW
    ]
    if len(near) == 1:
        return {"entry": near[0], "match_type": "DATE_AMOUNT", "confidence": "FUZZY", "claimed_by_other": False,
                "note": f"No ledger entry has this UTR; ledger entry {near[0]['ledger_ref']} has the same amount and was posted within one day, so it is a likely match only."}
    note = f"No ledger entry has this UTR, and {len(near)} entries fit by amount and date, so the match is ambiguous." if near else "No ledger entry has this UTR or a same-amount entry within one day."
    return {"entry": None, "match_type": "NONE", "confidence": "NONE", "claimed_by_other": False, "note": note}

