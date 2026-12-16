select
    session_id,
    ts_s,
    heart_rate_bpm,
    spo2_pct,
    signal_quality
from read_csv('{{ var("raw_data_path") }}/samples.csv', header = true)
