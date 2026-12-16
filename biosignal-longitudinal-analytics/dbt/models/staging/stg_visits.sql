select
    visit_id,
    subject_id,
    visit_number,
    study_day,
    visit_status
from read_csv('{{ var("raw_data_path") }}/visits.csv', header = true)
