select
    session_id,
    n_samples,
    n_missing,
    n_hr_out_of_range,
    n_spo2_out_of_range,
    n_implausible_jumps,
    n_duplicate_ts,
    n_gap_flags,
    n_flatline_flags,
    pct_good
from read_csv('{{ var("processed_data_path") }}/validation_summary.csv', header = true)
