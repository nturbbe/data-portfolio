# Data — SYNTHETIC ONLY

`stream_events.csv` is **invented** by `scripts/generate_stream.py`
(fixed seed 42). It is **not** real hospital data, **not** Epic data,
and contains **no patient data** — only hourly aggregate counts per
fictional unit (ED, ICU, MedSurg, Oncology).

## Files

| File | Rows | Grain |
| --- | --- | --- |
| `stream_events.csv` | 1,344 + header | one row per unit-hour: `timestamp`, `unit`, `bed_requests`, `avg_wait_minutes`, `admissions`, `discharges`, `ed_arrivals` |

## Window

2026-11-02 to 2026-11-15 (14 days). Designed-in signal: days 12–14
surge for ED + MedSurg (wait x1.35, bed requests x1.25), and a
one-hour ED spike on day 8 at 14:00 (wait 120 min, 40 bed requests).

## Regenerate

```bash
python3 scripts/generate_stream.py
# deterministic: same seed (42) => same file
```
