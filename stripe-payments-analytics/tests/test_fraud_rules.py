"""Tests for src/fraud_rules.py — handcrafted cases, no synthetic data needed."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))

from fraud_rules import (  # noqa: E402
    AMOUNT_THRESHOLD_CENTS,
    amount_threshold_flag,
    duplicate_flag,
    evaluate_payment,
    velocity_flag,
)


def _pay(pid="pay_000001", customer="cust_00001", merchant="merch_001",
         amount_cents=5000, ts="2026-09-10 12:00:00"):
    return {"payment_id": pid, "customer_id": customer, "merchant_id": merchant,
            "amount_cents": amount_cents, "created_at": ts}


def test_velocity_flag_fires_on_sixth_attempt_in_60_minutes():
    base = _pay(ts="2026-09-10 12:00:00")
    history = [_pay(pid=f"pay_hist_{i}", ts=f"2026-09-10 11:{10 + i * 9:02d}:00")
               for i in range(5)]
    # history: 5 prior attempts 11:10-11:46 + this one at 12:00 = 6 in window
    assert velocity_flag(base, history) is True


def test_velocity_flag_does_not_fire_at_five_attempts():
    base = _pay(ts="2026-09-10 12:00:00")
    history = [_pay(pid=f"pay_hist_{i}", ts=f"2026-09-10 11:{15 + i * 10:02d}:00")
               for i in range(4)]
    assert velocity_flag(base, history) is False


def test_velocity_flag_ignores_attempts_outside_window():
    base = _pay(ts="2026-09-10 12:00:00")
    history = [_pay(pid=f"pay_hist_{i}", ts="2026-09-10 10:00:00") for i in range(10)]
    assert velocity_flag(base, history) is False


def test_velocity_flag_ignores_other_customers():
    base = _pay(ts="2026-09-10 12:00:00")
    history = [_pay(pid=f"pay_hist_{i}", customer="cust_99999",
                    ts=f"2026-09-10 11:{10 + i * 9:02d}:00") for i in range(6)]
    assert velocity_flag(base, history) is False


def test_amount_threshold_flag_at_and_above_2500():
    assert amount_threshold_flag(_pay(amount_cents=AMOUNT_THRESHOLD_CENTS)) is True
    assert amount_threshold_flag(_pay(amount_cents=AMOUNT_THRESHOLD_CENTS + 1)) is True
    assert amount_threshold_flag(_pay(amount_cents=AMOUNT_THRESHOLD_CENTS - 1)) is False
    assert amount_threshold_flag(_pay(amount_cents=100)) is False


def test_duplicate_flag_fires_within_10_minutes():
    base = _pay(pid="pay_000002", ts="2026-09-10 12:05:00")
    history = [_pay(pid="pay_000001", ts="2026-09-10 12:00:00")]
    assert duplicate_flag(base, history) is True


def test_duplicate_flag_does_not_fire_after_10_minutes():
    base = _pay(pid="pay_000002", ts="2026-09-10 12:11:00")
    history = [_pay(pid="pay_000001", ts="2026-09-10 12:00:00")]
    assert duplicate_flag(base, history) is False


def test_duplicate_flag_requires_same_amount_and_merchant():
    base = _pay(pid="pay_000002", ts="2026-09-10 12:05:00")
    assert duplicate_flag(base, [_pay(pid="pay_000001", amount_cents=9999,
                                      ts="2026-09-10 12:00:00")]) is False
    assert duplicate_flag(base, [_pay(pid="pay_000001", merchant="merch_002",
                                      ts="2026-09-10 12:00:00")]) is False


def test_duplicate_flag_ignores_itself():
    base = _pay(ts="2026-09-10 12:00:00")
    assert duplicate_flag(base, [base]) is False


def test_evaluate_payment_clean_payment_is_low_risk():
    result = evaluate_payment(_pay(), [])
    assert result == {"velocity_flag": False, "amount_threshold_flag": False,
                      "duplicate_flag": False, "risk_score": 0, "risk_tier": "low"}


def test_evaluate_payment_single_flag_is_medium():
    result = evaluate_payment(_pay(amount_cents=300_000), [])
    assert result["risk_score"] == 1 and result["risk_tier"] == "medium"


def test_evaluate_payment_two_flags_is_high():
    base = _pay(pid="pay_000002", amount_cents=300_000, ts="2026-09-10 12:05:00")
    history = [_pay(pid="pay_000001", amount_cents=300_000, ts="2026-09-10 12:00:00")]
    result = evaluate_payment(base, history)
    assert result["risk_score"] == 2 and result["risk_tier"] == "high"
    assert result["duplicate_flag"] is True and result["amount_threshold_flag"] is True
