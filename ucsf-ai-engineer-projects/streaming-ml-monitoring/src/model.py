"""Lightweight streaming inference: rolling baselines + z-scores.

Stdlib only — no scikit-learn in this environment (checked
2026-11-30: ``import sklearn`` fails), and none is needed for this
step. The "model" is a per-unit, per-metric rolling baseline
(mean/std over the last N events) with a z-score scorer. That is
deliberately simple and labelled as such: it demonstrates streaming
feature handling, online scoring, and threshold alerting, not a
trained ML model. A trained model (e.g. sklearn IsolationForest)
can replace :func:`score` behind the same interface later.
"""
from __future__ import annotations

import math
import statistics
from collections import deque

DEFAULT_WINDOW = 24  # hours of history per unit/metric


class RollingBaseline:
    """Rolling mean/std over the last ``window`` values.

    ``stats()`` describes the window *before* the current value is
    added, so a value is never scored against a baseline that
    already contains it.
    """

    def __init__(self, window: int = DEFAULT_WINDOW):
        self.window = window
        self._values: deque[float] = deque(maxlen=window)

    def __len__(self) -> int:
        return len(self._values)

    def stats(self) -> tuple[float | None, float | None]:
        if len(self._values) < 2:
            return None, None
        return statistics.fmean(self._values), statistics.pstdev(self._values)

    def add(self, value: float) -> None:
        self._values.append(float(value))


def zscore(value: float, mean: float | None, std: float | None) -> float | None:
    """Standard score; None when the baseline is too small or flat."""
    if mean is None or std is None or std == 0:
        return None
    return (value - mean) / std


def score(value: float, baseline: RollingBaseline, min_history: int = 12) -> dict:
    """Score one value against its rolling baseline.

    Returns ``{"z": ..., "mean": ..., "std": ..., "scored": bool}``.
    ``scored`` is False during warm-up (fewer than ``min_history``
    prior values), when the event is logged but not alerted on.
    """
    mean, std = baseline.stats()
    z = zscore(value, mean, std) if len(baseline) >= min_history else None
    return {"z": z, "mean": mean, "std": std, "scored": z is not None}


def is_anomaly(z: float | None, threshold: float = 3.0) -> bool:
    return z is not None and abs(z) >= threshold
