"""Generate the synthetic biosignal dataset (seed 42) into data/raw/."""
from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from biosignal.generate import generate

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data" / "raw"
RAW.mkdir(parents=True, exist_ok=True)

if __name__ == "__main__":
    tables = generate(seed=42)
    for name, df in tables.items():
        path = RAW / f"{name}.csv"
        df.to_csv(path, index=False)
        print(f"{name}: {len(df):,} rows -> {path}")
