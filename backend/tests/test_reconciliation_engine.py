from datetime import datetime, timedelta, timezone

from app.reconciliation.engine import reconcile_loan
from app.reconciliation.matcher import find_match

NOW = datetime(2026, 12, 5, 10, 0, tzinfo=timezone.utc)
LOAN = dict(id="l1", loan_ref="LN-1", emi_paise=850000, source_reported_balance_paise=1_000_000, ledger_balance_paise=1_000_000, ledger_synced_at=NOW)
SRC = {"s1": dict(id="s1", code="SRC-A", status="ACTIVE", last_sync_at=NOW - timedelta(hours=2)), "s2": dict(id="s2", code="SRC-B", status="ACTIVE", last_sync_at=NOW - timedelta(hours=2))}


def txn(i="t1", ref="412345678901", amount=850000, status="SUCCESS", at=NOW - timedelta(days=3), src="s1", ingested=NOW - timedelta(days=3)):
    return dict(id=i, txn_ref=ref, amount_paise=amount, source_status=status, txn_at=at, source_id=src, ingested_at=ingested)


def entry(i="e1", utr="412345678901", amount=850000, posted=NOW - timedelta(days=3)):
    return dict(id=i, ledger_ref="LED-" + i, utr=utr, amount_paise=amount, posted_at=posted)


def run(txns, entries, sources=SRC, rules=None, loan=LOAN):
    groups = {}
    for t in txns:
        groups.setdefault(t["txn_ref"], []).append(t)
    return reconcile_loan(loan, txns, entries, sources, groups, NOW, 24, rules)


def kinds(results):
    return sorted(e["type"] for r in results for e in r["exceptions"])


def test_exact_utr_match_is_matched_and_provisional():
    r = run([txn()], [entry()])[0]
    assert r["record"]["status"] == "MATCHED" and r["record"]["match_confidence"] == "EXACT" and r["record"]["diff_paise"] == 0 and r["exceptions"] == []
    assert r["record"]["allocation"] == "PROVISIONAL" and r["record"]["details"]["balance_state"] == "PROVISIONAL"  # no lender rule data


def test_amount_difference_reports_exact_paise():
    r = run([txn(amount=1200000)], [entry(amount=1150000)])[0]
    assert r["record"]["status"] == "MISMATCH" and r["record"]["diff_paise"] == 50000 and kinds([r]) == ["AMOUNT_DIFFERENCE"]
    assert r["exceptions"][0]["source_amount_paise"] == 1200000 and r["exceptions"][0]["ledger_amount_paise"] == 1150000
    assert run([txn(amount=1100000)], [entry(amount=1150000)])[0]["record"]["diff_paise"] == -50000


def test_not_in_ledger():
    r = run([txn()], [])[0]
    assert r["record"]["status"] == "NOT_IN_LEDGER" and r["record"]["ledger_entry_found"] is False and r["record"]["match_confidence"] == "NONE"
    assert kinds([r]) == ["PAYMENT_NOT_IN_LEDGER"] and r["exceptions"][0]["diff_paise"] == 850000


def test_fuzzy_match_by_amount_and_one_day_window():
    r = run([txn()], [entry(utr="999999999999", posted=NOW - timedelta(days=3) + timedelta(hours=20))])[0]
    assert r["record"]["match_confidence"] == "FUZZY" and r["record"]["match_type"] == "DATE_AMOUNT" and r["record"]["status"] == "MATCHED" and r["exceptions"] == []
    far = run([txn()], [entry(utr="999999999999", posted=NOW - timedelta(days=3) + timedelta(hours=30))])[0]
    assert far["record"]["match_confidence"] == "NONE" and kinds([far]) == ["PAYMENT_NOT_IN_LEDGER"]
    other_amount = run([txn()], [entry(utr="999999999999", amount=850001)])[0]
    assert other_amount["record"]["match_confidence"] == "NONE"
    ambiguous = run([txn()], [entry("e1", "111111111111"), entry("e2", "222222222222")])[0]
    assert ambiguous["record"]["match_confidence"] == "NONE" and "ambiguous" in ambiguous["record"]["notes"]


def test_fuzzy_never_steals_an_entry_that_belongs_to_another_payment_by_utr():
    a, b = txn("t1", "412345678901"), txn("t2", "523456789012")
    out = run([a, b], [entry("e1", "412345678901"), entry("e2", "523456789012")])
    assert {r["txn"]["id"]: r["record"]["match_confidence"] for r in out} == {"t1": "EXACT", "t2": "EXACT"}
    lone = run([txn("t1", "712345678901")], [entry("e1", "412345678901")])[0]  # the only entry belongs to another UTR, which is not a payment here
    assert lone["record"]["match_confidence"] == "FUZZY"


def test_duplicate_reference_counts_one_payment_only():
    a = txn("t1", src="s1", ingested=NOW - timedelta(days=3))
    b = txn("t2", src="s2", ingested=NOW - timedelta(days=2))
    out = {r["txn"]["id"]: r for r in run([a, b], [entry()])}
    assert out["t1"]["record"]["status"] == "MATCHED" and out["t1"]["exceptions"] == []
    assert kinds([out["t2"]]) == ["DUPLICATE_REFERENCE"] and out["t2"]["record"]["status"] == "MISMATCH" and out["t2"]["record"]["details"]["duplicate_copy"] is True
    assert sum(1 for r in out.values() if r["record"]["ledger_entry_found"]) == 2  # both see the UTR, but only one claims the ledger entry
    assert "PAYMENT_NOT_IN_LEDGER" not in kinds(out.values())


def test_pending_payment_is_deferred_without_exception():
    r = run([txn(status="PENDING")], [])[0]
    assert r["record"]["status"] == "NOT_IN_LEDGER" and r["exceptions"] == [] and "deferred" in r["record"]["notes"]


def test_reversed_and_failed_payments():
    assert kinds(run([txn(status="REVERSED")], [])) == []  # both agree nothing was collected
    r = run([txn(status="REVERSED")], [entry()])[0]
    assert kinds([r]) == ["AMOUNT_DIFFERENCE"] and r["record"]["diff_paise"] == -850000 and "reversed" in r["exceptions"][0]["summary"].lower()
    assert kinds(run([txn(status="FAILED")], [entry()])) == ["AMOUNT_DIFFERENCE"]


def test_source_problems():
    stale = {"s1": {**SRC["s1"], "last_sync_at": NOW - timedelta(hours=120)}}
    assert kinds(run([txn()], [entry()], sources=stale)) == ["STALE_SOURCE"]
    assert kinds(run([txn()], [entry()], sources={"s1": {**SRC["s1"], "status": "DOWN"}})) == ["SOURCE_UNAVAILABLE"]
    assert kinds(run([txn()], [entry()], sources={})) == ["SOURCE_UNAVAILABLE"]
    never = {"s1": {**SRC["s1"], "last_sync_at": None}}
    assert kinds(run([txn()], [entry()], sources=never)) == ["STALE_SOURCE"]


def test_allocation_rules_and_fee_handling():
    rules = {"mode": "EMI_MULTIPLES"}
    ok = run([txn()], [entry()], rules=rules)[0]
    assert ok["record"]["allocation"] == "ALLOCATED" and ok["exceptions"] == [] and ok["record"]["details"]["balance_state"] == "CONFIRMED"
    odd = run([txn(amount=700000)], [entry(amount=700000)], rules=rules)[0]
    assert odd["record"]["allocation"] == "UNKNOWN" and kinds([odd]) == ["ALLOCATION_UNKNOWN"] and odd["record"]["details"]["balance_state"] == "PROVISIONAL"
    fee = run([txn(amount=850000)], [entry(amount=849000)], rules={"fee_paise": 1000})[0]
    assert fee["record"]["diff_paise"] == 0 and fee["exceptions"] == [] and "fee" in fee["record"]["notes"]
    assert kinds(run([txn(amount=850000)], [entry(amount=849000)], rules={"fee_paise": 500})) == ["AMOUNT_DIFFERENCE"]


def test_balance_comparison_is_reported_not_hidden():
    loan = {**LOAN, "source_reported_balance_paise": 150000, "ledger_balance_paise": 1_000_000}
    r = run([txn()], [entry()], loan=loan)[0]
    assert r["record"]["details"]["balance"]["difference_paise"] == -850000 and r["record"]["details"]["balance_state"] == "PROVISIONAL"


def test_find_match_claimed_flag():
    m = find_match(txn(), [entry()], {"e1"}, set())
    assert m["entry"]["id"] == "e1" and m["claimed_by_other"] is True and m["confidence"] == "EXACT"


def test_summary_uses_indian_grouping_for_paise():
    big = run([txn(amount=12_345_600)], [entry(amount=1_000_000)])[0]
    assert "(1,13,45,600 paise)" in big["exceptions"][0]["summary"]
    assert "(50,000 paise)" in run([txn(amount=1200000)], [entry(amount=1150000)])[0]["exceptions"][0]["summary"]
    assert "(500 paise)" in run([txn(amount=850500)], [entry(amount=850000)])[0]["exceptions"][0]["summary"]
