select
    session_id,
    visit_id,
    subject_id,
    duration_s,
    sampling_hz,
    device
from read_csv('{{ var("raw_data_path") }}/sessions.csv', header = true)
