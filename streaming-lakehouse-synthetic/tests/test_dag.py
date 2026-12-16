"""DAG structure tests. Skipped when Airflow is not installed, so the
pipeline tests still run with the standard library only."""
import sys
import unittest
from pathlib import Path

try:
    from airflow.models import DagBag

    HAS_AIRFLOW = True
except ImportError:
    HAS_AIRFLOW = False

DAGS_DIR = Path(__file__).resolve().parents[1] / "dags"


@unittest.skipUnless(HAS_AIRFLOW, "Airflow not installed")
class TestDag(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.dag_bag = DagBag(dag_folder=str(DAGS_DIR), include_examples=False)
        cls.dag = cls.dag_bag.dags["streaming_lakehouse_daily"]

    def test_dag_imports_without_errors(self):
        self.assertEqual(self.dag_bag.import_errors, {})

    def test_task_count_and_chain(self):
        expected = [
            "check_source_ready",
            "generate_bronze_events",
            "process_microbatches",
            "build_gold_aggregates",
            "run_data_quality_checks",
            "publish_run_summary",
        ]
        self.assertEqual([t.task_id for t in self.dag.topological_sort()], expected)
        for upstream, downstream in zip(expected, expected[1:]):
            self.assertIn(
                downstream,
                self.dag.get_task(upstream).downstream_task_ids,
            )

    def test_retries_and_catchup_configured(self):
        self.assertFalse(self.dag.catchup)
        for task in self.dag.tasks:
            self.assertEqual(task.retries, 2)


if __name__ == "__main__":
    unittest.main()
