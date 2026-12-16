# UCSF Health Operations Analytics — dbt docs

SIDE PROJECT — SYNTHETIC DATA ONLY. Fictional hospital, fictional
encounters, no real PHI. Built to demonstrate the Databricks / Spark,
SSIS, Power BI / Data Fabric, Tableau Pulse, and Epic Clarity-style
modeling skills in the UCSF Data Engineer (EIA, Job 6939) and UCSF IT
Workforce Analyst postings.

Pipeline: synthetic CSVs (seed 42) → Spark-equivalent Python pipeline
→ dbt staging → intermediate → marts (DuckDB locally; Databricks
target documented, not executed).
