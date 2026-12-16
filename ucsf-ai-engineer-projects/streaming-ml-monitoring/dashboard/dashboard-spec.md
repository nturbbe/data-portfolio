# Dashboard spec — Real-time Operations Signal Monitor

**Status: spec only — the dashboard itself has NOT been built yet.**
Build it from `outputs/daily_metrics.csv` (Tableau Public: connect
to the CSV; Streamlit: read it with pandas) and
`outputs/monitoring.jsonl` for per-event detail.

## Data sources

| File | Grain | Use for |
| --- | --- | --- |
| `outputs/daily_metrics.csv` | 1 row / day / unit | throughput, mean wait, daily alert counts |
| `outputs/monitoring.jsonl` | 1 row / event | latency p50/p95, z-scores, alert timeline |
| `outputs/drift_report.json` | 1 row / unit.metric | drift flags (mean shift %, PSI) |
| `outputs/alerts.csv` | 1 row / alert | alert counts by unit and rule |

## Charts (6)

1. **Throughput** — line chart, `date` × `SUM(bed_requests)`, coloured by `unit`.
2. **Mean wait minutes** — line chart, `date` × `mean_wait_minutes` by unit, with a reference line at 60 min (the alert threshold).
3. **Latency** — bar/line of processing latency p50 and p95 per day from `monitoring.jsonl` (expect sub-millisecond; the point is the pipeline, not the size).
4. **Drift** — table/heatmap, unit × metric, colour = `mean_shift_pct`, flag where `drifted` is true (expect ED + MedSurg wait/bed-requests in days 12–14).
5. **Alert counts** — stacked bar, `date` × alert count by `unit`.
6. **Alert timeline** — scatter/Gantt of `alerts.csv`, `timestamp` × `unit`, coloured by `metric`, annotated with the day-8 14:00 ED spike.

## Filters

- Date range (applies to charts 1, 2, 5, 6)
- Unit filter (all charts)

## Streamlit equivalent

One page, same six sections: `st.line_chart` for 1–3 (from
`daily_metrics.csv` / `monitoring.jsonl` aggregates), `st.dataframe`
for the drift report (4), `st.bar_chart` for 5, and a timeline
(`st.scatter_chart` on `alerts.csv`) for 6. Refresh by re-running
`scripts/stream_simulator.py` + `scripts/drift_check.py`.

## How to build it (Tableau Public)

1. Run the generator + simulator + drift check so all four output
   files exist.
2. Tableau Public → Connect to Text File → `daily_metrics.csv`
   (charts 1, 2, 5); add `monitoring.jsonl` flattened to CSV for 3
   and 6 (or pre-aggregate it with pandas first).
3. Build the six worksheets above, combine into one dashboard.
4. Publish to Tableau Public, add the link to the portfolio site
   and README.
