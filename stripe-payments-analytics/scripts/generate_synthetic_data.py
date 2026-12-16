"""Synthetic payments data generator — seed 42, deterministic.

Generates fictional merchants, customers, payment attempts, refunds and
disputes for a Stripe-style payments analytics side project.

SYNTHETIC DATA ONLY. No real payment data, no real card numbers
(card values are clearly fake tokens like tok_visa_4242 — the 4242
test-card suffix is Stripe's own published test value, not a real card),
no real merchant names. Never present as work experience.
"""
import csv
import hashlib
import random
from datetime import datetime, timedelta
from pathlib import Path

SEED = 42
START = datetime(2026, 9, 1)
DAYS = 90  # 2026-09-01 .. 2026-11-29
N_MERCHANTS = 25
N_CUSTOMERS = 2000
N_PAYMENTS = 12000

OUT = Path(__file__).resolve().parent.parent / "data" / "raw"

MERCHANT_WORDS_A = [
    "Northwind", "Bluepeak", "Copperline", "Fernwood", "Harborlight",
    "Ironwood", "Juniper", "Kestrel", "Lakeside", "Maplecrest",
    "Oakhaven", "Pinefield", "Quartz", "Ridgeline", "Silverfern",
    "Timberline", "Umber", "Violet", "Willowbrook", "Yellowpine",
    "Zephyr", "Alder", "Birchwood", "Cedarfall", "Dunmore",
]
MERCHANT_WORDS_B = [
    "Outfitters", "Goods", "Supply Co.", "Market", "Studio",
    "Bakery", "Coffee Roasters", "Apparel", "Home & Living", "Pet Co.",
    "Fitness", "Books", "Electronics", "Florist", "Toys",
    "Jewelry", "Outdoor", "Kitchen Co.", "Stationery", "Cycles",
    "Pharmacy", "Garden Center", "Delicatessen", "Textiles", "Workshop",
]
CATEGORIES = [
    "retail", "food_and_beverage", "apparel", "home_goods", "health_fitness",
    "electronics", "grocery", "services", "entertainment", "travel",
]
COUNTRIES = ["US", "US", "US", "US", "US", "CA", "GB", "DE", "FR", "AU", "JP", "MX"]
CURRENCIES = {"US": "USD", "CA": "CAD", "GB": "GBP", "DE": "EUR", "FR": "EUR",
              "AU": "AUD", "JP": "JPY", "MX": "MXN"}
CARD_BRANDS = ["Visa", "Mastercard", "Amex", "Discover"]
# Stripe-published test-card last-4 values only — never real card numbers.
TEST_LAST4 = {"Visa": "4242", "Mastercard": "5555", "Amex": "0005", "Discover": "1117"}


def fake_token(rng, brand):
    return f"tok_{brand.lower()}_{rng.randint(100000, 999999)}"


def main():
    rng = random.Random(SEED)
    OUT.mkdir(parents=True, exist_ok=True)

    # --- merchants ---
    merchants = []
    for i in range(N_MERCHANTS):
        name = f"{MERCHANT_WORDS_A[i]} {MERCHANT_WORDS_B[i]}"
        merchants.append({
            "merchant_id": f"merch_{i + 1:03d}",
            "merchant_name": name,
            "category": CATEGORIES[i % len(CATEGORIES)],
            "country": COUNTRIES[i % len(COUNTRIES)],
            "onboarded_date": (START - timedelta(days=rng.randint(30, 900))).date().isoformat(),
            # Base auth rate varies by merchant (0.88-0.97); drives merchant ranking.
            "base_auth_rate": round(rng.uniform(0.88, 0.97), 3),
        })
    with open(OUT / "merchants.csv", "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(merchants[0].keys()))
        w.writeheader(); w.writerows(merchants)

    # --- customers ---
    customers = []
    for i in range(N_CUSTOMERS):
        brand = rng.choice(CARD_BRANDS)
        country = rng.choice(COUNTRIES)
        customers.append({
            "customer_id": f"cust_{i + 1:05d}",
            "country": country,
            "card_brand": brand,
            # Fake tokenised card reference only — no PAN, no expiry, no CVC.
            "card_token": fake_token(rng, brand),
            "card_last4": TEST_LAST4[brand],
            "created_date": (START - timedelta(days=rng.randint(1, 700))).date().isoformat(),
            "is_new_customer": rng.random() < 0.25,
        })
    with open(OUT / "customers.csv", "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(customers[0].keys()))
        w.writeheader(); w.writerows(customers)

    # Merchant size weights (lognormal spread) so the merchant ranking
    # is meaningful instead of flat-uniform.
    merchant_weights = [round(2.718 ** rng.gauss(0, 0.7), 3) for _ in merchants]

    # --- payments (attempt grain) ---
    payments = []
    refunds = []
    disputes = []
    # A small set of "fraud-ring" customers who transact at high velocity.
    fraud_ring = set(rng.sample([c["customer_id"] for c in customers], 12))
    dup_pool = []  # (customer_id, merchant_id, amount_cents, ts) for duplicate injection
    for n in range(N_PAYMENTS):
        merch = rng.choices(merchants, weights=merchant_weights, k=1)[0]
        cust = rng.choice(customers)
        day = rng.randint(0, DAYS - 1)
        # Fraud-ring customers cluster their attempts in bursts.
        if cust["customer_id"] in fraud_ring and rng.random() < 0.6:
            base = START + timedelta(days=day, hours=rng.randint(0, 20))
            ts = base + timedelta(minutes=rng.randint(0, 45))
        else:
            ts = START + timedelta(days=day, minutes=rng.randint(0, 1439))
        # Lognormal-ish ticket: median ~$48, long tail; JPY amounts are larger nominally.
        # 0.5% of attempts are large tickets ($2,500-$4,999) so the
        # amount-threshold fraud rule actually fires on real rows.
        if rng.random() < 0.005:
            amount = round(rng.uniform(2500, 4999), 2)
        else:
            amount = round(rng.lognormvariate(3.85, 0.95), 2)
        amount = max(1.00, min(amount, 4999.00))
        currency = CURRENCIES[cust["country"]]
        if currency == "JPY":
            # Yen has no minor unit: store the yen value directly as
            # amount_cents so magnitudes stay comparable (~$50 ticket).
            amount_cents = int(round(amount * 110))
        else:
            amount_cents = int(round(amount * 100))
        brand = cust["card_brand"]
        # Authorization: merchant base rate, worse for very large tickets
        # and for fraud-ring customers (issuer declines suspicious velocity).
        p_auth = merch["base_auth_rate"]
        if amount >= 2500:
            p_auth -= 0.10
        if cust["customer_id"] in fraud_ring:
            p_auth -= 0.15
        auth_status = "approved" if rng.random() < p_auth else "declined"
        decline_reason = "" if auth_status == "approved" else rng.choice(
            ["insufficient_funds", "do_not_honor", "suspected_fraud", "expired_card", "incorrect_cvc"])
        captured_cents = 0
        if auth_status == "approved":
            # ~4% of approvals are voided before capture.
            captured_cents = 0 if rng.random() < 0.04 else amount_cents
        payment_id = f"pay_{n + 1:06d}"
        payments.append({
            "payment_id": payment_id,
            "merchant_id": merch["merchant_id"],
            "customer_id": cust["customer_id"],
            "created_at": ts.strftime("%Y-%m-%d %H:%M:%S"),
            "amount_cents": amount_cents,
            "currency": currency,
            "card_brand": brand,
            "country": cust["country"],
            "auth_status": auth_status,
            "decline_reason": decline_reason,
            "captured_amount_cents": captured_cents,
            "is_fraud_ring_customer": cust["customer_id"] in fraud_ring,
        })
        # Inject exact duplicates: same customer/merchant/amount within 10 min.
        if rng.random() < 0.008:
            dup_ts = ts + timedelta(minutes=rng.randint(1, 9))
            dup_id = f"pay_{N_PAYMENTS + len(dup_pool) + 1:06d}"
            dup_auth = "approved" if rng.random() < p_auth else "declined"
            payments.append({
                "payment_id": dup_id,
                "merchant_id": merch["merchant_id"],
                "customer_id": cust["customer_id"],
                "created_at": dup_ts.strftime("%Y-%m-%d %H:%M:%S"),
                "amount_cents": amount_cents,
                "currency": currency,
                "card_brand": brand,
                "country": cust["country"],
                "auth_status": dup_auth,
                "decline_reason": "" if dup_auth == "approved" else "suspected_fraud",
                "captured_amount_cents": amount_cents if dup_auth == "approved" else 0,
                "is_fraud_ring_customer": cust["customer_id"] in fraud_ring,
            })
            dup_pool.append(dup_id)
        # Refunds: ~5% of captured payments, full or partial.
        if captured_cents > 0 and rng.random() < 0.05:
            refund_cents = captured_cents if rng.random() < 0.7 else int(captured_cents * 0.5)
            refunds.append({
                "refund_id": f"ref_{len(refunds) + 1:05d}",
                "payment_id": payment_id,
                "merchant_id": merch["merchant_id"],
                "created_at": (ts + timedelta(days=rng.randint(0, 14))).strftime("%Y-%m-%d %H:%M:%S"),
                "refund_amount_cents": refund_cents,
                "refund_reason": rng.choice(["requested_by_customer", "duplicate", "fraudulent", "product_not_received"]),
            })
        # Disputes/chargebacks: ~1.5% of captured payments.
        if captured_cents > 0 and rng.random() < 0.015:
            disputes.append({
                "dispute_id": f"disp_{len(disputes) + 1:05d}",
                "payment_id": payment_id,
                "merchant_id": merch["merchant_id"],
                "created_at": (ts + timedelta(days=rng.randint(1, 30))).strftime("%Y-%m-%d %H:%M:%S"),
                "dispute_amount_cents": captured_cents,
                "dispute_reason": rng.choice(["fraudulent", "product_not_received", "unrecognized", "duplicate", "credit_not_processed"]),
                "dispute_status": rng.choice(["won", "lost", "under_review", "lost", "won"]),
            })

    # Velocity bursts: each fraud-ring customer makes 3 bursts of 7
    # attempts inside ~50 minutes, so the velocity rule (>5 in 60 min)
    # actually fires on real rows instead of only in unit tests.
    n_bursts = 0
    for cust_id in sorted(fraud_ring):
        cust = next(c for c in customers if c["customer_id"] == cust_id)
        for _ in range(3):
            day = rng.randint(0, DAYS - 1)
            start = START + timedelta(days=day, hours=rng.randint(0, 20),
                                      minutes=rng.randint(0, 59))
            for j in range(7):
                merch = rng.choices(merchants, weights=merchant_weights, k=1)[0]
                ts = start + timedelta(minutes=j * rng.randint(3, 8))
                # The 6th burst attempt (j==5) is also a large ticket, so
                # velocity + amount-threshold overlap and the high-risk
                # tier (2+ rules) actually occurs in the data.
                if j == 5:
                    amount = round(rng.uniform(2500, 4000), 2)
                else:
                    amount = round(rng.lognormvariate(3.85, 0.95), 2)
                amount = max(1.00, min(amount, 4999.00))
                currency = CURRENCIES[cust["country"]]
                amount_cents = int(round(amount * 110)) if currency == "JPY" else int(round(amount * 100))
                auth = "approved" if rng.random() < merch["base_auth_rate"] - 0.15 else "declined"
                payments.append({
                    "payment_id": f"pay_{len(payments) + 1:06d}",
                    "merchant_id": merch["merchant_id"],
                    "customer_id": cust_id,
                    "created_at": ts.strftime("%Y-%m-%d %H:%M:%S"),
                    "amount_cents": amount_cents,
                    "currency": currency,
                    "card_brand": cust["card_brand"],
                    "country": cust["country"],
                    "auth_status": auth,
                    "decline_reason": "" if auth == "approved" else "suspected_fraud",
                    "captured_amount_cents": amount_cents if auth == "approved" else 0,
                    "is_fraud_ring_customer": True,
                })
                n_bursts += 1

    payments.sort(key=lambda p: p["created_at"])
    with open(OUT / "payments.csv", "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(payments[0].keys()))
        w.writeheader(); w.writerows(payments)
    with open(OUT / "refunds.csv", "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(refunds[0].keys()))
        w.writeheader(); w.writerows(refunds)
    with open(OUT / "disputes.csv", "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(disputes[0].keys()))
        w.writeheader(); w.writerows(disputes)

    print(f"merchants={len(merchants)} customers={len(customers)} "
          f"payments={len(payments)} refunds={len(refunds)} disputes={len(disputes)} "
          f"fraud_ring_customers={len(fraud_ring)} injected_duplicates={len(dup_pool)} "
          f"velocity_burst_payments={n_bursts}")


if __name__ == "__main__":
    main()
