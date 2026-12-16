import json
import os
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
import lakehouse_tasks as lt


class TestLakehouseTasks(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.env = mock.patch.dict(
            os.environ, {"LAKEHOUSE_OUTPUT_ROOT": self.tmp.name}
        )
        self.env.start()

    def tearDown(self):
        self.env.stop()
        self.tmp.cleanup()

    def run_day(self, ds):
        lt.check_source_ready(ds)
        lt.generate_bronze_events(ds)
        lt.process_microbatches(ds)
        lt.build_gold_aggregates(ds)
        lt.run_data_quality_checks(ds)
        return lt.publish_run_summary(ds)

    def test_full_day_run_passes_dq(self):
        summary = self.run_day("2026-12-15")
        self.assertEqual(summary["events_in_log"], 965)
        self.assertGreater(summary["silver_orders"], 0)
        self.assertTrue(summary["dq_passed"])
        self.assertEqual(
            sum(g["orders"] for g in summary["gold_by_status"].values()),
            summary["silver_orders"],
        )

    def test_rerun_same_date_is_idempotent(self):
        first = self.run_day("2026-12-15")
        gold_path = Path(self.tmp.name) / "2026-12-15" / "gold_summary.json"
        first_bytes = gold_path.read_bytes()
        second = self.run_day("2026-12-15")  # retry / backfill re-run
        self.assertEqual(first, second)
        self.assertEqual(gold_path.read_bytes(), first_bytes)

    def test_different_dates_are_independent_partitions(self):
        a = self.run_day("2026-12-13")
        b = self.run_day("2026-12-14")
        self.assertNotEqual(a["seed"], b["seed"])
        for ds in ("2026-12-13", "2026-12-14"):
            self.assertTrue(
                (Path(self.tmp.name) / ds / "run_summary.json").exists()
            )

    def test_dq_blocks_bad_data(self):
        with mock.patch.dict(os.environ, {"LAKEHOUSE_DEMO_BAD_DATA": "1"}):
            lt.generate_bronze_events("2026-12-10")
            lt.process_microbatches("2026-12-10")
            lt.build_gold_aggregates("2026-12-10")
            with self.assertRaises(ValueError):
                lt.run_data_quality_checks("2026-12-10")

    def test_flaky_source_fails_once_then_recovers(self):
        with mock.patch.dict(os.environ, {"LAKEHOUSE_DEMO_FLAKY_SOURCE": "1"}):
            with self.assertRaises(RuntimeError):
                lt.check_source_ready("2026-12-15")
            # Airflow retry: second attempt succeeds.
            self.assertTrue(lt.check_source_ready("2026-12-15")["source_ready"])


if __name__ == "__main__":
    unittest.main()
