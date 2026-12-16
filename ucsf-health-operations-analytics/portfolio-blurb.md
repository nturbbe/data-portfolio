# Portfolio blurb — UCSF Health Operations Analytics

**SIDE PROJECT — SYNTHETIC DATA ONLY. Not work experience.**

Health-operations analytics on fully synthetic hospital data
(seed 42): 8 fictional units, 90 days of bed census, staffing
hours, and 3,000 synthetic encounters with reconciled charge
lines — no real patients, no PHI. A Spark-shaped pipeline joins
census to staffing and reconciles every encounter's charges
(3,000/3,000, 100%), then dbt models it staging → intermediate →
marts with 46 passing data-quality tests. The marts feed a
Power BI / Data Fabric monitoring spec and a Tableau Pulse
metric set: 74.01% average occupancy, 15,188 patient days,
3.28-day average length of stay, and a 4.76% overtime share.

The project also covers the surrounding enterprise surface: a
Databricks notebook (designed for Databricks, run locally as a
Spark-equivalent), an SSIS nightly-load design, and a HIPAA-aware
governance note with a PHI-column guard enforced in code and
tests. Built to demonstrate Databricks/Spark, dbt, SSIS, Power BI
/ Data Fabric, Tableau Pulse, and Epic Clarity-style modeling
for health-operations data engineering.
