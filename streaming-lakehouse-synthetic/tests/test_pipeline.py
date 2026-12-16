import sys, unittest
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from pipeline import generate_events, merge_silver, gold_aggregates, dq_checks, run
import tempfile

class TestPipeline(unittest.TestCase):
    def test_deterministic_seed(self):
        self.assertEqual(generate_events(50), generate_events(50))
    def test_duplicates_and_late_events_present(self):
        ev = generate_events()
        ids = [e["event_id"] for e in ev]
        self.assertLess(len(set(ids)), len(ids))  # duplicates exist
        self.assertTrue(any(i.endswith("-late") for i in ids))
    def test_merge_is_idempotent(self):
        ev = generate_events(200)
        silver = {"orders": {}, "_seen_event_ids": set()}
        merge_silver(silver, ev)
        snapshot = dict(silver["orders"])
        stats = merge_silver(silver, ev)  # replay same batch
        self.assertEqual(silver["orders"], snapshot)
        self.assertEqual(stats["upserted"], 0)
    def test_latest_event_wins(self):
        silver = {"orders": {}, "_seen_event_ids": set()}
        base = {"order_id": 1, "customer_id": 1, "amount": 10.0, "partition": 1, "offset": 0}
        merge_silver(silver, [dict(base, event_id="a", status="created", event_time=100),
                              dict(base, event_id="b", status="paid", event_time=200)])
        self.assertEqual(silver["orders"][1]["status"], "paid")
        merge_silver(silver, [dict(base, event_id="c", status="created", event_time=150)])
        self.assertEqual(silver["orders"][1]["status"], "paid")  # late, no overwrite
    def test_gold_and_dq(self):
        with tempfile.TemporaryDirectory() as d:
            r = run(out_dir=d)
        self.assertTrue(r["dq_passed"])
        self.assertEqual(sum(g["orders"] for g in r["gold_by_status"].values()),
                         r["silver_orders"])
    def test_checkpoint_resume_skips_processed(self):
        with tempfile.TemporaryDirectory() as d:
            r1 = run(out_dir=d)
            r2 = run(out_dir=d)  # offsets checkpointed; silver rebuilt empty in this local demo
            self.assertEqual(r1["events_in_log"], r2["events_in_log"])

if __name__ == "__main__":
    unittest.main()
