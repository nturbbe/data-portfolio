#!/usr/bin/env python3
"""
Synthetic data generator for the Benchling-style Biotech SaaS Analytics
portfolio project.

ALL DATA IS FICTIONAL AND SYNTHETIC. No real company, patient, Benchling,
or Salesforce data is used. Company names, people, emails, and numbers are
invented by a seeded random generator (seed 42) so every run is
deterministic and reproducible.

Outputs (data/raw/):
  accounts.csv        ~40 fictional biotech customer accounts (Salesforce-like)
  users.csv           ~200 synthetic users belonging to those accounts
  opportunities.csv   ~200 GTM opportunities (Salesforce-like)
  sales_targets.csv   quarterly quota targets by segment
  product_events.csv  ~30,000 product behavioural events over 90 days
  ai_agent_runs.csv   ~2,000 AI agent runs (telemetry) over 90 days

Date window: 2026-09-01 .. 2026-11-29 (90 days).

Usage:
    python3 scripts/generate_synthetic_data.py [--out data/raw]
Requires: Python 3.10+ standard library only.
"""
import argparse
import csv
import os
import random
from datetime import date, datetime, timedelta

SEED = 42
START = date(2026, 9, 1)
END = date(2026, 11, 29)
DAYS = (END - START).days + 1  # 90

rng = random.Random(SEED)

# ---------------------------------------------------------------- accounts
ACCOUNT_PREFIXES = [
    "Helix", "Nova", "Vireo", "Kestrel", "Lumen", "Apex", "Meridian", "Solace",
    "Cinder", "Alder", "Beacon", "Cypher", "Drift", "Ember", "Fjord", "Glacier",
    "Harbor", "Ion", "Juniper", "Keystone", "Lotus", "Mosaic", "Nimbus", "Onyx",
    "Prairie", "Quartz", "Ridgeline", "Summit", "Tundra", "Umbra", "Vertex",
    "Willow", "Zephyr", "Aurora", "Borealis", "Cascade", "Delta", "Echo",
    "Falcon", "Garnet",
]
ACCOUNT_SUFFIXES = [
    "Bio", "Therapeutics", "Genomics", "Biosciences", "Pharma", "Labs",
    "Biologics", "Health", "Life Sciences", "Oncology",
]
SEGMENTS = ["Enterprise", "Mid-Market", "SMB"]
SEGMENT_WEIGHTS = [0.30, 0.45, 0.25]
SEGMENT_ARR = {"Enterprise": (500_000, 2_500_000), "Mid-Market": (120_000, 500_000), "SMB": (20_000, 120_000)}
REGIONS = ["North America", "Europe", "Asia-Pacific"]
INDUSTRY_SUBTYPES = ["Therapeutics", "Diagnostics", "Genomics", "Cell & Gene Therapy",
                     "Agricultural Biotech", "Research Tools"]
FIRST_NAMES = ["Alex", "Priya", "Jordan", "Maya", "Sam", "Elena", "David", "Nina",
               "Chris", "Fatima", "Lucas", "Grace", "Omar", "Hannah", "Victor", "Iris"]
LAST_NAMES = ["Chen", "Patel", "Kim", "Garcia", "Novak", "Singh", "Lopez", "Wang",
              "Ahmed", "Fischer", "Tanaka", "Rossi", "Kaur", "Meyer", "Silva", "Osei"]

# ------------------------------------------------------------- event taxonomy
# Must stay in sync with docs/taxonomy.yml and dbt/seeds/taxonomy_events.csv.
EVENT_TYPES = [
    ("experiment_created", 0.14, "experiment"),
    ("experiment_completed", 0.10, "experiment"),
    ("notebook_entry_created", 0.16, "notebook_entry"),
    ("registry_entry_created", 0.10, "registry_entry"),
    ("registry_entry_updated", 0.08, "registry_entry"),
    ("sequence_uploaded", 0.07, "sequence"),
    ("ai_agent_invoked", 0.09, "ai_run"),
    ("ai_result_accepted", 0.05, "ai_run"),
    ("ai_result_rejected", 0.02, "ai_run"),
    ("sample_created", 0.07, "sample"),
    ("workflow_run_started", 0.04, "workflow_run"),
    ("workflow_run_completed", 0.03, "workflow_run"),
    ("collaboration_comment_added", 0.03, "comment"),
    ("file_uploaded", 0.02, "file"),
]

STAGES = ["Prospecting", "Qualification", "Proposal", "Negotiation", "Closed Won", "Closed Lost"]
STAGE_WEIGHTS = [0.18, 0.20, 0.16, 0.14, 0.20, 0.12]
OPEN_STAGES = {"Prospecting", "Qualification", "Proposal", "Negotiation"}

AI_AGENTS = [
    ("experiment-designer", 0.30, 0.88),
    ("notebook-summarizer", 0.25, 0.93),
    ("protocol-assistant", 0.25, 0.85),
    ("registry-curator", 0.20, 0.90),
]
MODELS = ["llm-fast", "llm-standard", "llm-advanced"]
MODEL_COST_PER_1K = {"llm-fast": 0.002, "llm-standard": 0.008, "llm-advanced": 0.025}


def _date_in_window():
    return START + timedelta(days=rng.randrange(DAYS))


def _ts_on(d):
    # Business-hours weighted timestamp.
    hour = rng.choices(range(24), weights=[1, 1, 1, 1, 1, 1, 2, 4, 8, 10, 10, 9, 8, 9, 10, 10, 9, 7, 5, 3, 2, 1, 1, 1])[0]
    minute = rng.randrange(60)
    second = rng.randrange(60)
    return datetime(d.year, d.month, d.day, hour, minute, second).isoformat(sep=" ")


def generate(out_dir):
    os.makedirs(out_dir, exist_ok=True)

    # --- accounts ---------------------------------------------------------
    names = set()
    accounts = []
    for i in range(1, 41):
        while True:
            name = f"{rng.choice(ACCOUNT_PREFIXES)} {rng.choice(ACCOUNT_SUFFIXES)}"
            if name not in names:
                names.add(name)
                break
        segment = rng.choices(SEGMENTS, weights=SEGMENT_WEIGHTS)[0]
        lo, hi = SEGMENT_ARR[segment]
        arr = rng.randrange(lo, hi, 1000)
        first = rng.choice(FIRST_NAMES)
        last = rng.choice(LAST_NAMES)
        domain = name.lower().replace(" ", "").replace("&", "and") + ".example.com"
        accounts.append({
            "account_id": f"ACC-{i:03d}",
            "account_name": name,
            "segment": segment,
            "region": rng.choices(REGIONS, weights=[0.6, 0.25, 0.15])[0],
            "industry_subtype": rng.choice(INDUSTRY_SUBTYPES),
            "arr_usd": arr,
            "cs_health_score": rng.randrange(45, 99),
            "primary_contact_name": f"{first} {last}",
            "primary_contact_email": f"{first.lower()}.{last.lower()}@{domain}",
            "primary_contact_phone": f"+1-415-555-{rng.randrange(100, 1000):03d}",
            "created_date": str(_date_in_window() - timedelta(days=rng.randrange(200, 900))),
        })

    # --- users ------------------------------------------------------------
    users = []
    uid = 1
    for acc in accounts:
        n_users = rng.choices([2, 3, 4, 5, 6, 8], weights=[0.1, 0.2, 0.25, 0.2, 0.15, 0.1])[0]
        for _ in range(n_users):
            first = rng.choice(FIRST_NAMES)
            last = rng.choice(LAST_NAMES)
            domain = acc["account_name"].lower().replace(" ", "").replace("&", "and") + ".example.com"
            users.append({
                "user_id": f"USR-{uid:04d}",
                "account_id": acc["account_id"],
                "user_name": f"{first} {last}",
                "user_email": f"{first.lower()}.{last.lower()}{uid}@{domain}",
                "role": rng.choices(["Scientist", "Lab Manager", "Bioinformatician", "Admin"],
                                    weights=[0.55, 0.2, 0.15, 0.1])[0],
                "created_date": str(_date_in_window() - timedelta(days=rng.randrange(30, 700))),
            })
            uid += 1
    users_by_account = {}
    for u in users:
        users_by_account.setdefault(u["account_id"], []).append(u)

    # --- opportunities ----------------------------------------------------
    opportunities = []
    for i in range(1, 201):
        acc = rng.choice(accounts)
        stage = rng.choices(STAGES, weights=STAGE_WEIGHTS)[0]
        lo, hi = SEGMENT_ARR[acc["segment"]]
        amount = rng.randrange(max(10_000, lo // 4), hi, 1000)
        created = _date_in_window() - timedelta(days=rng.randrange(0, 120))
        close = created + timedelta(days=rng.randrange(30, 180))
        opportunities.append({
            "opportunity_id": f"OPP-{i:04d}",
            "account_id": acc["account_id"],
            "opportunity_name": f"{acc['account_name']} - {rng.choice(['Platform', 'Enterprise', 'Expansion', 'Renewal'])} {rng.choice(['2026', '2027'])}",
            "stage": stage,
            "amount_usd": amount,
            "created_date": str(created),
            "close_date": str(close),
            "owner_name": f"{rng.choice(FIRST_NAMES)} {rng.choice(LAST_NAMES)}",
        })

    # --- sales targets ----------------------------------------------------
    targets = []
    for segment in SEGMENTS:
        for quarter, quota in (("2026Q3", {"Enterprise": 4_000_000, "Mid-Market": 2_500_000, "SMB": 800_000}[segment]),
                               ("2026Q4", {"Enterprise": 4_500_000, "Mid-Market": 2_800_000, "SMB": 900_000}[segment])):
            targets.append({"segment": segment, "quarter": quarter, "quota_usd": quota})

    # --- product events ---------------------------------------------------
    event_names = [e[0] for e in EVENT_TYPES]
    event_weights = [e[1] for e in EVENT_TYPES]
    entity_by_event = {e[0]: e[2] for e in EVENT_TYPES}
    events = []
    for i in range(1, 30_001):
        acc = rng.choice(accounts)
        user = rng.choice(users_by_account[acc["account_id"]])
        name = rng.choices(event_names, weights=event_weights)[0]
        d = _date_in_window()
        events.append({
            "event_id": f"EVT-{i:06d}",
            "event_ts": _ts_on(d),
            "account_id": acc["account_id"],
            "user_id": user["user_id"],
            "event_name": name,
            "project_id": f"PRJ-{rng.randrange(1, 120):03d}",
            "entity_type": entity_by_event[name],
            "entity_id": f"{entity_by_event[name].upper()}-{rng.randrange(1, 5000):04d}",
        })

    # --- AI agent runs ----------------------------------------------------
    agent_names = [a[0] for a in AI_AGENTS]
    agent_weights = [a[1] for a in AI_AGENTS]
    agent_pass = {a[0]: a[2] for a in AI_AGENTS}
    ai_runs = []
    for i in range(1, 2001):
        acc = rng.choice(accounts)
        user = rng.choice(users_by_account[acc["account_id"]])
        agent = rng.choices(agent_names, weights=agent_weights)[0]
        model = rng.choices(MODELS, weights=[0.35, 0.45, 0.20])[0]
        prompt_tokens = rng.randrange(200, 4000)
        completion_tokens = rng.randrange(100, 2500)
        total = prompt_tokens + completion_tokens
        cost = round(total / 1000 * MODEL_COST_PER_1K[model], 4)
        latency = rng.randrange(400, 12000) if model != "llm-advanced" else rng.randrange(1500, 25000)
        ai_runs.append({
            "run_id": f"RUN-{i:05d}",
            "run_ts": _ts_on(_date_in_window()),
            "account_id": acc["account_id"],
            "user_id": user["user_id"],
            "agent_name": agent,
            "model_name": model,
            "prompt_tokens": prompt_tokens,
            "completion_tokens": completion_tokens,
            "total_tokens": total,
            "latency_ms": latency,
            "eval_pass": "true" if rng.random() < agent_pass[agent] else "false",
            "cost_usd": cost,
        })

    files = {
        "accounts.csv": accounts,
        "users.csv": users,
        "opportunities.csv": opportunities,
        "sales_targets.csv": targets,
        "product_events.csv": events,
        "ai_agent_runs.csv": ai_runs,
    }
    for fname, rows in files.items():
        path = os.path.join(out_dir, fname)
        with open(path, "w", newline="") as f:
            w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
            w.writeheader()
            w.writerows(rows)
        print(f"{fname}: {len(rows)} rows -> {path}")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default="data/raw")
    args = ap.parse_args()
    generate(args.out)


if __name__ == "__main__":
    main()
