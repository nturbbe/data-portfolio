"""Unit tests for the streaming-ml-monitoring model and drift checks.

Stdlib unittest only (no pytest in this environment).
Run from the project root:
    python3 -m unittest discover -s tests -v
"""
import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from src.drift import compare_periods  # noqa: E402
from src.model import RollingBaseline, is_anomaly, score, zscore  # noqa: E402
from src.monitoring import WAIT_ALERT_MINUTES, check_alerts  # noqa: E402


class TestRollingBaseline(unittest.TestCase):
    def test_mean_std_over_window(self):
        b = RollingBaseline(window=3)
        b.add(10)
        b.add(20)
        mean, std = b.stats()
        self.assertAlmostEqual(mean, 15.0)
        self.assertAlmostEqual(std, 5.0)
        b.add(30)  # window is 3: [10, 20, 30] -> mean 20
        mean, _ = b.stats()
        self.assertAlmostEqual(mean, 20.0)
        b.add(40)  # window slides: [20, 30, 40] -> mean 30
        mean, _ = b.stats()
        self.assertAlmostEqual(mean, 30.0)

    def test_stats_none_when_too_small(self):
        b = RollingBaseline()
        b.add(5)
        self.assertEqual(b.stats(), (None, None))

    def test_zscore_and_anomaly(self):
        self.assertAlmostEqual(zscore(13, 10, 1), 3.0)
        self.assertIsNone(zscore(13, 10, 0))  # flat baseline -> unscored
        self.assertTrue(is_anomaly(3.5))
        self.assertFalse(is_anomaly(2.9))

    def test_score_warmup_not_scored(self):
        b = RollingBaseline()
        for v in range(5):
            b.add(float(v))
        self.assertFalse(score(99.0, b)["scored"])
        for v in range(5, 15):
            b.add(float(v))
        r = score(99.0, b)
        self.assertTrue(r["scored"])
        self.assertGreater(r["z"], 3.0)


class TestAlerts(unittest.TestCase):
    def test_wait_threshold_fires(self):
        scores = {"avg_wait_minutes": {"z": 1.0, "mean": 30.0, "std": 5.0},
                  "bed_requests": {"z": 0.5, "mean": 10.0, "std": 2.0}}
        alerts = check_alerts("ED", "2026-11-09T14:00:00",
                              {"avg_wait_minutes": WAIT_ALERT_MINUTES,
                               "bed_requests": 12}, scores)
        self.assertEqual(len(alerts), 1)
        self.assertEqual(alerts[0]["metric"], "avg_wait_minutes")

    def test_no_alert_on_normal_event(self):
        scores = {"avg_wait_minutes": {"z": 0.2, "mean": 30.0, "std": 5.0},
                  "bed_requests": {"z": -0.3, "mean": 10.0, "std": 2.0}}
        alerts = check_alerts("ICU", "2026-11-09T14:00:00",
                              {"avg_wait_minutes": 22.0, "bed_requests": 6},
                              scores)
        self.assertEqual(alerts, [])


class TestDrift(unittest.TestCase):
    def test_shifted_series_flagged(self):
        base = [10.0] * 100
        recent = [14.0] * 40  # exact +40% shift
        r = compare_periods(base, recent)
        self.assertTrue(r["drifted"])
        self.assertAlmostEqual(r["mean_shift_pct"], 40.0, delta=0.5)

    def test_identical_series_not_flagged(self):
        base = [10.0 + (i % 3) for i in range(100)]
        r = compare_periods(base, list(base[:40]))
        self.assertFalse(r["drifted"])
        self.assertAlmostEqual(r["mean_shift_pct"], 0.0, delta=1.0)


if __name__ == "__main__":
    unittest.main()
