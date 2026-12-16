select
    subject_id,
    sex,
    age_group,
    study_arm
from read_csv('{{ var("raw_data_path") }}/subjects.csv', header = true)
