#!/usr/bin/env python3
"""Structural tests for dags/benchling_daily_elt.py.

Airflow is NOT installed in this repo (no scheduler run is possible
locally), so these tests parse the DAG file with `ast` instead of
importing it: they assert the DAG id, schedule, task ids, task groups,
and the dependency chain. This validates the DAG's structure, not an
Airflow execution — see README.md "Verification status".

Run:  python3 -m unittest discover -s tests -v   (stdlib only)
"""
import ast
import os
import unittest

PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DAG_PATH = os.path.join(PROJECT_ROOT, "dags", "benchling_daily_elt.py")

EXPECTED_TASKS = {
    "extract_product_events",
    "extract_salesforce",
    "extract_ai_telemetry",
    "dbt_seed",
    "dbt_run",
    "dbt_test",
    "dq_check",
    "export_marts",
}

# (upstream, downstream) pairs the DAG must contain, in order.
EXPECTED_CHAIN = [
    ("extract", "dbt_seed"),
    ("dbt_seed", "dbt_run"),
    ("dbt_run", "dbt_test"),
    ("dbt_test", "dq_check_task"),
    ("dq_check_task", "export_marts"),
]


def load_dag_ast():
    with open(DAG_PATH) as f:
        return ast.parse(f.read())


def string_literals(node):
    """All string constant values in an AST node."""
    return [n.value for n in ast.walk(node) if isinstance(n, ast.Constant)
            and isinstance(n.value, str)]


class TestDagStructure(unittest.TestCase):
    def setUp(self):
        self.tree = load_dag_ast()
        self.source = open(DAG_PATH).read()

    def test_file_parses(self):
        self.assertIsInstance(self.tree, ast.Module)

    def test_dag_id_and_schedule(self):
        self.assertIn('"benchling_daily_elt"', self.source)
        self.assertIn("0 6 * * *", self.source)  # daily 06:00 UTC
        self.assertIn("catchup=False", self.source)

    def test_all_tasks_defined(self):
        literals = set(string_literals(self.tree))
        for task in EXPECTED_TASKS:
            self.assertIn(task, literals, f"task_id {task!r} missing")

    def test_extract_task_group(self):
        self.assertIn('group_id="extract"', self.source)

    def test_dependency_chain(self):
        for upstream, downstream in EXPECTED_CHAIN:
            self.assertIn(f"{upstream} >> {downstream}", self.source,
                          f"missing dependency {upstream} >> {downstream}")

    def test_dbt_test_before_export(self):
        """Tests must gate the export: no dashboard refresh on failures."""
        self.assertLess(self.source.index("dbt_test"),
                        self.source.index("export_marts"))
        self.assertIn("dbt_test >> dq_check_task >> export_marts", self.source)

    def test_retries_and_sla_present(self):
        self.assertIn("retries", self.source)
        self.assertIn("retry_delay", self.source)
        self.assertIn("sla", self.source)

    def test_no_credentials_in_dag(self):
        # No credential *values* / assignments in the DAG file. (The word
        # "Secrets" legitimately appears in the docstring explaining that
        # secrets live in an Airflow connection, not in this file.)
        import re
        for pattern in (r"password\s*=", r"private_key\s*=",
                        r"api_key\s*=", r"secret\s*=",
                        r"sk-[A-Za-z0-9]{8,}"):
            self.assertIsNone(re.search(pattern, self.source, re.IGNORECASE),
                              f"DAG must not contain a credential matching {pattern!r}")

    def test_dq_check_function_defined(self):
        self.assertIn("def dq_check(", self.source)
        # The gate must cover freshness, nulls, and negatives.
        for check in ("adoption_has_rows_today", "events_fresh",
                      "no_null_eval_pass_rate", "gtm_pipeline_nonnegative"):
            self.assertIn(check, self.source)

    def test_no_snowflake_branch_in_local_run(self):
        # The DAG targets prod (Snowflake); it must not claim a local run.
        self.assertIn("--target prod", self.source)


if __name__ == "__main__":
    unittest.main()
