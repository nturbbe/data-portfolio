"""Fraud / risk rules for the synthetic payments project.

Pure-Python rules operating on payment-attempt dicts (the same grain as
``data/raw/payments.csv``). Rules are deliberately simple and explainable —
the kind of first-pass rules a payments analyst would prototype before a
model — and each rule is covered by pytest tests in ``tests/``.

Rules
-----
1. velocity_flag: more than ``VELOCITY_MAX_TXNS`` attempts by the same
   customer within ``VELOCITY_WINDOW_MINUTES`` (default 5 in 60 min).
2. amount_threshold_flag: single attempt at or above ``AMOUNT_THRESHOLD_CENTS``
   (default $2,500 = 250_000 cents).
3. duplicate_flag: same customer + merchant + amount_cents within
   ``DUPLICATE_WINDOW_MINUTES`` (default 10 min) of an earlier attempt.

``risk_score`` is the count of rules triggered (0-3); ``risk_tier`` maps
0 -> low, 1 -> medium, 2+ -> high.
"""
from datetime import datetime, timedelta

VELOCITY_MAX_TXNS = 5
VELOCITY_WINDOW_MINUTES = 60
AMOUNT_THRESHOLD_CENTS = 250_000  # $2,500
DUPLICATE_WINDOW_MINUTES = 10


def _parse(ts):
    return datetime.strptime(ts, "%Y-%m-%d %H:%M:%S")


def velocity_flag(payment, history):
    """True if this payment is the 6th+ attempt by the same customer
    within the trailing 60-minute window (including itself)."""
    ts = _parse(payment["created_at"])
    window_start = ts - timedelta(minutes=VELOCITY_WINDOW_MINUTES)
    # +1 counts the payment itself: 5 priors + this one = 6 in window.
    count = 1 + sum(
        1 for h in history
        if h["customer_id"] == payment["customer_id"]
        and window_start <= _parse(h["created_at"]) <= ts
    )
    return count > VELOCITY_MAX_TXNS


def amount_threshold_flag(payment):
    """True if the attempt amount is at or above $2,500."""
    return int(payment["amount_cents"]) >= AMOUNT_THRESHOLD_CENTS


def duplicate_flag(payment, history):
    """True if an earlier attempt exists with the same customer, merchant
    and amount within the trailing 10 minutes."""
    ts = _parse(payment["created_at"])
    window_start = ts - timedelta(minutes=DUPLICATE_WINDOW_MINUTES)
    return any(
        h["payment_id"] != payment["payment_id"]
        and h["customer_id"] == payment["customer_id"]
        and h["merchant_id"] == payment["merchant_id"]
        and int(h["amount_cents"]) == int(payment["amount_cents"])
        and window_start <= _parse(h["created_at"]) < ts
        for h in history
    )


def evaluate_payment(payment, history):
    """Evaluate all rules for one payment. Returns a dict of flags,
    a 0-3 risk score and a low/medium/high tier."""
    flags = {
        "velocity_flag": velocity_flag(payment, history),
        "amount_threshold_flag": amount_threshold_flag(payment),
        "duplicate_flag": duplicate_flag(payment, history),
    }
    score = sum(1 for v in flags.values() if v)
    tier = "low" if score == 0 else ("medium" if score == 1 else "high")
    return {**flags, "risk_score": score, "risk_tier": tier}
