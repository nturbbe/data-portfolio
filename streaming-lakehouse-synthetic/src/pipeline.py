"""Synthetic streaming-lakehouse pipeline (portfolio project, seed 42).

Local, standard-library-only execution of the patterns used by
Kafka -> Spark Structured Streaming -> Delta Lake systems:
partitioned append-only event log, micro-batch consumption with
checkpointed offsets, idempotent upsert/merge into silver tables,
late-arriving data handling, and gold aggregates with DQ checks.

This is NOT production Kafka/Spark/Databricks. No broker, JVM, or
cloud account is used; the log and tables are local JSON files so the
logic can be run and tested anywhere.
"""
import json, random
from collections import defaultdict
from pathlib import Path

SEED = 42
PARTITIONS = 3

def generate_events(n=900, seed=SEED, base_time=1_700_000_000):
    """Synthetic order events, including duplicates and late arrivals.

    ``base_time`` is the start of the event day (epoch seconds). The
    Airflow tasks pass the logical date's midnight so each daily
    partition contains that day's events; the default keeps the
    original standalone demo deterministic.
    """
    rng = random.Random(seed)
    events = []
    for i in range(n):
        order_id = rng.randint(1, 300)
        events.append({
            "event_id": f"evt-{i:05d}",
            "order_id": order_id,
            "customer_id": rng.randint(1, 80),
            "amount": round(rng.uniform(5, 500), 2),
            "status": rng.choice(["created", "paid", "shipped", "refunded"]),
            "event_time": base_time + rng.randint(0, 86_400),
            "partition": order_id % PARTITIONS,
        })
    # ~5% exact duplicates (at-least-once delivery)
    events += [dict(e) for e in rng.sample(events, n // 20)]
    # late arrivals: older event_time appended at the end of the log
    for e in rng.sample(events[:100], 20):
        late = dict(e); late["event_id"] += "-late"
        late["event_time"] -= 7_200; late["status"] = "paid"
        events.append(late)
    rng.shuffle(events)
    for p in range(PARTITIONS):
        offset = 0
        for e in events:
            if e["partition"] == p:
                e["offset"] = offset; offset += 1
    return events

class Checkpoint:
    def __init__(self, path):
        self.path = Path(path)
        self.offsets = json.loads(self.path.read_text()) if self.path.exists() else {}
    def get(self, partition): return self.offsets.get(str(partition), -1)
    def commit(self, partition, offset):
        self.offsets[str(partition)] = offset
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self.path.write_text(json.dumps(self.offsets, indent=2))

def merge_silver(silver, batch):
    """Idempotent upsert: dedupe by event_id; latest event_time wins per order.
    Replaying the same batch changes nothing (exactly-once effect)."""
    seen = silver.setdefault("_seen_event_ids", set())
    orders = silver.setdefault("orders", {})
    stats = {"read": len(batch), "duplicates_skipped": 0, "late_applied": 0, "upserted": 0}
    for e in sorted(batch, key=lambda x: x["event_time"]):
        if e["event_id"] in seen:
            stats["duplicates_skipped"] += 1; continue
        seen.add(e["event_id"])
        cur = orders.get(e["order_id"])
        if cur and e["event_time"] < cur["event_time"]:
            stats["late_applied"] += 1  # recorded, does not overwrite newer state
            continue
        orders[e["order_id"]] = {k: e[k] for k in
            ("order_id", "customer_id", "amount", "status", "event_time")}
        stats["upserted"] += 1
    return stats

def gold_aggregates(silver):
    by_status = defaultdict(lambda: {"orders": 0, "revenue": 0.0})
    for o in silver["orders"].values():
        g = by_status[o["status"]]; g["orders"] += 1; g["revenue"] += o["amount"]
    return {k: {"orders": v["orders"], "revenue": round(v["revenue"], 2)}
            for k, v in sorted(by_status.items())}

def dq_checks(silver, gold):
    checks = {
        "no_null_order_id": all(o["order_id"] is not None for o in silver["orders"].values()),
        "positive_amounts": all(o["amount"] > 0 for o in silver["orders"].values()),
        "gold_matches_silver_count": sum(g["orders"] for g in gold.values()) == len(silver["orders"]),
        "valid_statuses": all(o["status"] in {"created","paid","shipped","refunded"}
                              for o in silver["orders"].values()),
    }
    return checks

def run(out_dir="outputs", batch_size=200, events=None):
    out = Path(out_dir); out.mkdir(parents=True, exist_ok=True)
    events = events if events is not None else generate_events()
    (out / "bronze_events.json").write_text(json.dumps(events, indent=2))
    ckpt = Checkpoint(out / "checkpoint.json")
    silver = {"orders": {}, "_seen_event_ids": set()}
    totals = defaultdict(int)
    pending = [e for e in events if e["offset"] > ckpt.get(e["partition"])]
    pending.sort(key=lambda e: (e["partition"], e["offset"]))
    for i in range(0, len(pending), batch_size):
        batch = pending[i:i + batch_size]
        for k, v in merge_silver(silver, batch).items(): totals[k] += v
        for p in range(PARTITIONS):
            offs = [e["offset"] for e in batch if e["partition"] == p]
            if offs: ckpt.commit(p, max(offs))
    gold = gold_aggregates(silver)
    checks = dq_checks(silver, gold)
    result = {"synthetic": True, "seed": SEED, "events_in_log": len(events),
              "silver_orders": len(silver["orders"]), "batch_stats": dict(totals),
              "gold_by_status": gold, "dq_checks": checks,
              "dq_passed": all(checks.values())}
    (out / "gold_summary.json").write_text(json.dumps(result, indent=2))
    return result

if __name__ == "__main__":
    print(json.dumps(run(), indent=2))
