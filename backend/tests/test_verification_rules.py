from dataclasses import replace
from datetime import datetime, timedelta, timezone

import pytest

from app.core import config
from app.verification import rules
from app.verification.engine import evaluate
from app.verification.normalize import normalize_record
from app.verification.rules import Context

NOW = datetime(2026, 12, 5, 10, 0, tzinfo=timezone.utc)


def txn(**over):
    base = dict(id="t1", txn_ref="412345678901", loan_ref_reported="LN-1", borrower_ref_reported="BRW-1", amount_paise=850000, mode="UPI", source_status="SUCCESS", txn_at=NOW - timedelta(days=3), source_id="s1")
    return {**base, **over}


def ctx(**over):
    base = Context(txn=txn(), source=dict(id="s1", code="SRC-X", status="ACTIVE", is_simulated=True, last_sync_at=NOW - timedelta(hours=2)),
                   loan=dict(loan_ref="LN-1", borrower_id="b1", principal_paise=10_000_000), borrower=dict(borrower_ref="BRW-1"), others=[], now=NOW, freshness_hours=24)
    return replace(base, **over)


def failed(c):
    return evaluate(c)["failed_checks"]


def test_normalize_trims_uppercases_and_converts():
    raw = {"txn_ref": "  nach20261204004 ", "loan_ref": " ln-1001", "borrower_ref": "brw-001 ", "amount": " 8500.50 ", "mode": "nach", "status": "success", "txn_at": "2026-12-04T09:30:00+05:30"}
    out = normalize_record(raw)
    assert out["txn_ref"] == "NACH20261204004" and out["loan_ref_reported"] == "LN-1001" and out["borrower_ref_reported"] == "BRW-001"
    assert out["amount_paise"] == 850050 and isinstance(out["amount_paise"], int) and out["mode"] == "NACH" and out["source_status"] == "SUCCESS"
    assert out["txn_at"] == datetime(2026, 12, 4, 4, 0, tzinfo=timezone.utc) and out["txn_at"].utcoffset() == timedelta(0)
    assert raw["txn_ref"] == "  nach20261204004 "  # the raw record itself is never modified


@pytest.mark.parametrize("patch,reason", [
    ({"amount": 8500.5}, "floating-point"), ({"amount": "abc"}, "invalid amount"), ({"amount": "1,000"}, "invalid amount"), ({"amount": "12.345"}, "invalid amount"),
    ({"amount": ""}, "missing field: amount"), ({"txn_at": "2026-12-04T09:30:00"}, "no timezone"), ({"txn_at": "yesterday"}, "invalid timestamp"),
    ({"mode": "CARRIER_PIGEON"}, "unknown payment mode"), ({"status": "MAYBE"}, "unknown source status"), ({"txn_ref": "  "}, "missing field: txn_ref"),
])
def test_normalize_rejects_bad_records(patch, reason):
    raw = {"txn_ref": "412345678901", "loan_ref": "LN-1001", "borrower_ref": "BRW-001", "amount": "8500.00", "mode": "UPI", "status": "SUCCESS", "txn_at": "2026-12-04T09:30:00+05:30", **patch}
    with pytest.raises(ValueError, match=reason):
        normalize_record(raw)


def test_ten_checks_all_pass_gives_verified():
    out = evaluate(ctx())
    assert out["status"] == "VERIFIED" and len(out["checks"]) == 10 and out["failed_checks"] == []
    assert all(set(c) == {"name", "passed", "detail"} and c["passed"] for c in out["checks"])


@pytest.mark.parametrize("mode,ref,ok", [
    ("UPI", "412345678901", True), ("UPI", "41234567890", False), ("UPI", "41234567890A", False), ("IMPS", "123456789012", True),
    ("NACH", "NACH20261204004", True), ("NACH", "20261204004", False), ("NEFT", "SBIN123456789012", True), ("NEFT", "SBIN12345", False),
    ("CASH_AT_BRANCH", "RCPT0001", True), ("CASH_AT_BRANCH", "R1", False),
])
def test_utr_format_by_mode(mode, ref, ok):
    assert rules.utr_format(ctx(txn=txn(mode=mode, txn_ref=ref)))["passed"] is ok


def test_each_check_fails_for_its_own_reason():
    assert failed(ctx(source=None)) == ["source_registered_active", "freshness", "source_availability"]
    assert "source_registered_active" in failed(ctx(source={**ctx().source, "status": "DISABLED"}))
    assert failed(ctx(txn=txn(source_status="PENDING"))) == ["source_status"]
    assert failed(ctx(txn=txn(source_status="REVERSED"))) == ["source_status"]
    assert failed(ctx(loan=None)) == ["loan_borrower_match"]
    assert failed(ctx(borrower=dict(borrower_ref="BRW-9"))) == ["loan_borrower_match"]
    assert failed(ctx(source={**ctx().source, "last_sync_at": NOW - timedelta(hours=25)})) == ["freshness"]
    assert failed(ctx(source={**ctx().source, "last_sync_at": None})) == ["freshness"]
    assert failed(ctx(txn=txn(txn_ref=""))) == ["utr_format", "evidence_sufficiency"]
    assert failed(ctx(txn=txn(amount_paise=0))) == ["amount_sanity"]
    assert failed(ctx(txn=txn(amount_paise=10_000_001))) == ["amount_sanity"]  # more than the whole principal
    assert failed(ctx(txn=txn(txn_at=NOW + timedelta(hours=1)))) == ["timestamp_sanity"]
    assert failed(ctx(txn=txn(txn_at=NOW - timedelta(days=800)))) == ["timestamp_sanity"]
    assert failed(ctx(source={**ctx().source, "status": "DOWN"})) == ["source_availability"]


def test_freshness_boundary_uses_config_hours():
    edge = {**ctx().source, "last_sync_at": NOW - timedelta(hours=24)}
    assert rules.freshness(ctx(source=edge))["passed"] is True
    assert rules.freshness(replace(ctx(source=edge), freshness_hours=12))["passed"] is False


def test_duplicate_exact_and_similar():
    twin = txn(id="t2", source_id="s2")
    c = ctx(others=[twin])
    assert evaluate(c)["status"] == "DUPLICATE"
    similar = txn(id="t3", txn_ref="999999999999", txn_at=NOW - timedelta(days=3, hours=-5))
    assert evaluate(ctx(others=[similar]))["status"] == "MANUAL_REVIEW"
    far = txn(id="t4", txn_ref="999999999999", txn_at=NOW - timedelta(days=9))
    assert evaluate(ctx(others=[far]))["status"] == "VERIFIED"


def test_precedence_highest_wins():
    stale = {**ctx().source, "last_sync_at": NOW - timedelta(hours=100)}
    assert evaluate(ctx(source=stale, txn=txn(source_status="PENDING")))["status"] == "STALE_DATA"  # STALE_DATA outranks PENDING_CONFIRMATION
    assert evaluate(ctx(source=stale, loan=None))["status"] == "MISMATCH"
    assert evaluate(ctx(loan=None, others=[txn(id="t2", source_id="s2")]))["status"] == "DUPLICATE"
    assert evaluate(ctx(others=[txn(id="t2", source_id="s2")], txn=txn(txn_ref="123")))["status"] == "FAILED"  # bad UTR outranks everything
    assert evaluate(ctx(source=None, txn=txn(source_status="PENDING")))["status"] == "UNVERIFIED"
    assert evaluate(ctx(txn=txn(source_status="PENDING", txn_at=NOW + timedelta(days=1))))["status"] == "PENDING_CONFIRMATION"  # outranks MANUAL_REVIEW


def test_explanation_lists_every_failing_reason():
    out = evaluate(ctx(txn=txn(source_status="FAILED", amount_paise=0)))
    assert out["status"] == "FAILED" and "failed" in out["explanation"] and "zero or negative" in out["explanation"]


def test_freshness_hours_env_is_used():
    assert isinstance(config.FRESHNESS_HOURS, int) and config.FRESHNESS_HOURS == 24
