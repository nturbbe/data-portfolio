# Data — SYNTHETIC ONLY

`synthetic_notes.csv` is **invented** by
`scripts/generate_synthetic_notes.py` (fixed seed 42). It is **not**
real patient data, **not** real clinical notes, **not** Epic data,
and contains **no PHI**: patients appear only as fictional IDs
(`SYN-P001`…), with no names, dates of birth, MRNs, or real dates
of care.

## Files

| File | Rows | Grain |
| --- | --- | --- |
| `synthetic_notes.csv` | 120 + header | one row per synthetic ops note; columns `note_id`, `note_text`, `department`, `request_type`, `priority`, `beds_needed`, `follow_up_days` (empty = not stated / null) |

## Regenerate

```bash
python3 scripts/generate_synthetic_notes.py
# deterministic: same seed (42) => same file
```
