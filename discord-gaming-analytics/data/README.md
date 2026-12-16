# Data — SYNTHETIC ONLY

All files in `data/raw/` are **invented** by `scripts/generate_synthetic_data.py`
(fixed seed 42). They are **not** real Discord data, **not** real user data,
and **not** production data. Do not present them as such.

## Files

| File | Rows | Grain |
| --- | --- | --- |
| `users.csv` | 5,000 + header | one row per synthetic user |
| `games.csv` | 20 + header | one row per synthetic game |
| `sessions.csv` | 60,000 + header | one row per synthetic session |
| `experiment_assignments.csv` | 5,000 + header | one row per user, A/B assignment |

## Window

2026-09-01 to 2026-11-29 (90 days). Experiment
`game_recommendation_shelf_v1` assigned 2026-10-15:
treatment 2,559 users, control 2,441 users.

## Schema

### users.csv
`user_id` (U00001…), `signup_date`, `country`, `age_group`,
`platform` (desktop/mobile/console), `experiment_group`
(treatment/control), `recommended_game_id`

### games.csv
`game_id` (G01–G20), `game_name`, `genre`, `publisher`,
`release_year`, `is_free_to_play` (0/1), `avg_rating`

### sessions.csv
`session_id`, `user_id`, `game_id`, `session_date`,
`session_start_hour` (0–23), `duration_minutes` (5–240),
`messages_sent`, `voice_minutes`, `device`

### experiment_assignments.csv
`user_id`, `experiment_name`, `experiment_group`,
`assignment_date`, `recommended_game_id`

## Regenerate

```bash
python3 scripts/generate_synthetic_data.py
# deterministic: same seed (42) => same files
```
