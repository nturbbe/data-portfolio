"""Export dbt mart outputs from DuckDB to outputs/marts/*.csv and
outputs/dashboard_data.json (the measured numbers the dashboard spec
and README quote). Run after `dbt build` in dbt/.

Usage: .venv/bin/python scripts/export_marts.py
"""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / ".venv" / "lib" / "python3.12" / "site-packages"))

import duckdb  # noqa: E402

DB = ROOT / "dbt" / "dev.duckdb"
OUT = ROOT / "outputs" / "marts"
MARTS = [
    "mart_daily_payments_summary",
    "mart_merchant_performance",
    "mart_fraud_risk_daily",
    "mart_revenue_reconciliation",
]


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    con = duckdb.connect(str(DB), read_only=True)
    data = {}
    for mart in MARTS:
        # dbt-duckdb writes schema `marts` in database `main` as the
        # single DuckDB schema `main_marts`.
        df = con.execute(f"select * from main_marts.{mart} order by 1").fetchdf()
        df.to_csv(OUT / f"{mart}.csv", index=False)
        data[mart] = df.to_dict(orient="records")
        print(f"{mart}: {len(df)} rows -> outputs/marts/{mart}.csv")

    daily = data["mart_daily_payments_summary"]
    # The CSV export sorts by the first column (merchant_id); rank merchants
    # by net revenue here so top/bottom picks are genuinely ranked.
    merch = sorted(data["mart_merchant_performance"],
                   key=lambda m: m["net_revenue_dollars"], reverse=True)
    fraud = data["mart_fraud_risk_daily"]
    recon = data["mart_revenue_reconciliation"]
    n_attempts = sum(r["n_attempts"] for r in daily)
    n_approved = sum(r["n_approved"] for r in daily)
    n_captured = sum(r["n_captured"] for r in daily)
    captured = sum(r["captured_dollars"] for r in recon)
    authorized = sum(r["authorized_dollars"] for r in recon)
    refunded = sum(r["refunded_dollars"] for r in recon)
    lost = sum(r["chargeback_lost_dollars"] for r in recon)
    net = sum(r["net_revenue_dollars"] for r in recon)
    disputes = sum(r["n_disputes"] for r in daily)
    refunded_payments = sum(r["n_refunded_payments"] for r in daily)
    flagged = sum(r["n_any_flag"] for r in fraud)
    high = sum(r["n_high_risk"] for r in fraud)
    flagged_dollars = sum(r["flagged_captured_dollars"] for r in fraud)
    summary = {
        "window": f"{daily[0]['payment_date']} to {daily[-1]['payment_date']}",
        "n_days": len(daily),
        "n_attempts": int(n_attempts),
        "n_approved": int(n_approved),
        "n_captured": int(n_captured),
        "auth_rate_pct": round(100 * n_approved / n_attempts, 2),
        "capture_rate_pct": round(100 * n_captured / n_approved, 2),
        "authorized_dollars": round(authorized, 2),
        "captured_dollars": round(captured, 2),
        "uncaptured_authorized_dollars": round(authorized - captured, 2),
        "refunded_dollars": round(refunded, 2),
        "chargeback_lost_dollars": round(lost, 2),
        "net_revenue_dollars": round(net, 2),
        "net_retention_pct": round(100 * net / captured, 2),
        "avg_approved_ticket_dollars": round(
            sum(r["avg_approved_ticket_dollars"] * r["n_approved"] for r in daily) / n_approved, 2),
        "n_refunded_payments": int(refunded_payments),
        "refund_rate_pct": round(100 * refunded_payments / n_captured, 2),
        "n_disputes": int(disputes),
        "dispute_rate_pct": round(100 * disputes / n_captured, 2),
        "n_flagged_any_rule": int(flagged),
        "pct_flagged": round(100 * flagged / n_attempts, 2),
        "n_high_risk": int(high),
        "pct_high_risk": round(100 * high / n_attempts, 2),
        "flagged_captured_dollars": round(flagged_dollars, 2),
        "n_velocity_flagged": int(sum(r["n_velocity_flagged"] for r in fraud)),
        "n_amount_flagged": int(sum(r["n_amount_flagged"] for r in fraud)),
        "n_duplicate_flagged": int(sum(r["n_duplicate_flagged"] for r in fraud)),
        "top_merchant_by_net_revenue": merch[0]["merchant_name"],
        "top_merchant_net_revenue_dollars": round(merch[0]["net_revenue_dollars"], 2),
        "bottom_merchant_by_net_revenue": merch[-1]["merchant_name"],
        "bottom_merchant_net_revenue_dollars": round(merch[-1]["net_revenue_dollars"], 2),
        "highest_dispute_rate_merchant": max(merch, key=lambda m: m["dispute_rate_pct"])["merchant_name"],
        "highest_dispute_rate_pct": max(m["dispute_rate_pct"] for m in merch),
        "lowest_auth_rate_merchant": min(merch, key=lambda m: m["auth_rate_pct"])["merchant_name"],
        "lowest_auth_rate_pct": min(m["auth_rate_pct"] for m in merch),
        "best_auth_rate_merchant": max(merch, key=lambda m: m["auth_rate_pct"])["merchant_name"],
        "best_auth_rate_pct": max(m["auth_rate_pct"] for m in merch),
        "daily_net_revenue_min_dollars": round(min(r["net_revenue_dollars"] for r in daily), 2),
        "daily_net_revenue_max_dollars": round(max(r["net_revenue_dollars"] for r in daily), 2),
        "daily_attempts_min": int(min(r["n_attempts"] for r in daily)),
        "daily_attempts_max": int(max(r["n_attempts"] for r in daily)),
    }
    (ROOT / "outputs" / "dashboard_data.json").write_text(json.dumps(summary, indent=2))
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()
