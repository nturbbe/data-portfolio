"""Unit tests for the clinical-llm-eval-api stand-in extractor.

Stdlib unittest only (no pytest in this environment).
Run from the project root:
    python3 -m unittest discover -s tests -v
"""
import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from app.extractor import build_prompt, extract_fields  # noqa: E402
from scripts.run_eval import evaluate  # noqa: E402

NOTE_CLEAN = """Ops note SYN-N001 | 2026-11-10 08:00 | Patient SYN-P007
Department: Surgery
Request: bed_request
Priority: urgent
Beds needed: 2
Follow up in 3 days.
Summary: Post-operative recovery beds are needed on the unit for incoming cases."""

NOTE_NO_FOLLOWUP = """Ops note SYN-N002 | 2026-11-11 08:00 | Patient SYN-P011
Department: Oncology
Request: equipment_request
Priority: routine
Summary: A replacement unit is needed on the ward; the current one is out of service."""

NOTE_NEGATION = """Ops note SYN-N003 | 2026-11-12 08:00 | Patient SYN-P019
Department: Emergency
Request: bed_request
Priority: routine
Beds needed: 1
Follow up in 2 days.
Summary: Post-operative recovery beds are needed on the unit for incoming cases.
Note: The team noted 3 beds were freed yesterday on another unit."""


class TestExtractorV2(unittest.TestCase):
    def test_extracts_all_labelled_fields(self):
        r = extract_fields(NOTE_CLEAN, "v2")
        self.assertEqual(r["fields"], {
            "department": "surgery", "request_type": "bed_request",
            "priority": "urgent", "beds_needed": 2, "follow_up_days": 3,
        })
        self.assertEqual(r["abstained"], [])

    def test_abstains_when_follow_up_not_stated(self):
        r = extract_fields(NOTE_NO_FOLLOWUP, "v2")
        self.assertIsNone(r["fields"]["follow_up_days"])
        self.assertIsNone(r["fields"]["beds_needed"])  # not a bed request
        self.assertIn("follow_up_days", r["abstained"])
        self.assertEqual(r["fields"]["priority"], "routine")

    def test_ignores_distractor_numbers(self):
        r = extract_fields(NOTE_NEGATION, "v2")
        self.assertEqual(r["fields"]["beds_needed"], 1)  # label, not "3 beds freed"
        self.assertEqual(r["fields"]["priority"], "routine")

    def test_unknown_version_raises(self):
        with self.assertRaises(ValueError):
            extract_fields(NOTE_CLEAN, "v3")
        with self.assertRaises(ValueError):
            build_prompt(NOTE_CLEAN, "v3")


class TestExtractorV1KnownLimitation(unittest.TestCase):
    def test_v1_is_fooled_by_distractor_bed_count(self):
        # Documented limitation, not a bug to hide: v1 scans the whole
        # note and takes the FIRST number before "beds".
        r = extract_fields(NOTE_NEGATION, "v1")
        self.assertEqual(r["fields"]["beds_needed"], 3)


class TestEvalHarness(unittest.TestCase):
    def test_evaluate_scores_toy_rows(self):
        rows = [{
            "note_text": NOTE_CLEAN, "department": "surgery",
            "request_type": "bed_request", "priority": "urgent",
            "beds_needed": "2", "follow_up_days": "3",
        }]
        r = evaluate(rows, "v2")
        self.assertEqual(r["n_notes"], 1)
        self.assertEqual(r["overall_accuracy"], 1.0)
        self.assertEqual(r["abstention_rate"], 0.0)


if __name__ == "__main__":
    unittest.main()
