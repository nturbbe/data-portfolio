"""Drift comparison between a baseline period and a recent period.

Stdlib only. Reports, per metric:
* mean shift % (recent mean vs baseline mean)
* PSI (Population Stability Index) over 5 equal-width bins, with
  epsilon smoothing — the standard rule of thumb PSI > 0.2 flags
  meaningful drift, PSI > 0.1 is worth watching.
* ``drifted``: True when |mean shift| > 20% or PSI > 0.2.
"""
from __future__ import annotations

import math
import statistics

PSI_WATCH = 0.1
PSI_DRIFT = 0.2
SHIFT_DRIFT_PCT = 20.0
EPS = 1e-4


def _psi(baseline: list[float], recent: list[float], bins: int = 5) -> float:
    lo = min(min(baseline), min(recent))
    hi = max(max(baseline), max(recent))
    if hi == lo:
        return 0.0
    width = (hi - lo) / bins
    edges = [lo + width * i for i in range(bins + 1)]
    total = 0.0
    for i in range(bins):
        b_count = sum(1 for v in baseline if edges[i] <= v < edges[i + 1] or (i == bins - 1 and v == hi))
        r_count = sum(1 for v in recent if edges[i] <= v < edges[i + 1] or (i == bins - 1 and v == hi))
        b_share = max(b_count / len(baseline), EPS)
        r_share = max(r_count / len(recent), EPS)
        total += (r_share - b_share) * math.log(r_share / b_share)
    return total


def compare_periods(baseline: list[float], recent: list[float]) -> dict:
    """Compare two samples of one metric; return drift diagnostics."""
    b_mean = statistics.fmean(baseline)
    r_mean = statistics.fmean(recent)
    shift_pct = (r_mean - b_mean) / b_mean * 100 if b_mean else 0.0
    psi = _psi(baseline, recent)
    return {
        "baseline_mean": round(b_mean, 2),
        "recent_mean": round(r_mean, 2),
        "mean_shift_pct": round(shift_pct, 1),
        "psi": round(psi, 3),
        "drifted": abs(shift_pct) > SHIFT_DRIFT_PCT or psi > PSI_DRIFT,
    }
