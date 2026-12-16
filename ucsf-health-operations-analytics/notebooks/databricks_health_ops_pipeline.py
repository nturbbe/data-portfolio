# Databricks notebook: UCSF Health Operations Analytics
# MAGIC
# MAGIC # Health Operations Pipeline — Databricks notebook (DESIGN ARTIFACT)
# MAGIC
# MAGIC **DESIGNED for Databricks — NOT executed on Databricks.**
# MAGIC No Databricks workspace was available for this portfolio project;
# MAGIC the pipeline was executed locally as a Spark-equivalent run
# MAGIC (`scripts/spark_pipeline.py`, engine: pandas-local) and in dbt
# MAGIC on DuckDB. This notebook is the same logic expressed for a
# MAGIC Databricks / Unity Catalog workspace, ready to run there.
# MAGIC
# MAGIC **Synthetic data only.** Fictional hospital, synthetic encounter
# MAGIC IDs (ENC-...), no real PHI.
# MAGIC
# MAGIC Steps: bronze (raw CSVs) → silver (validated, joined) → gold
# MAGIC (marts for Power BI / Tableau Pulse).

# COMMAND ----------

# MAGIC %md
# MAGIC ## 1. Setup — Unity Catalog paths (fill in for your workspace)

# COMMAND ----------

CATALOG = "workspace"          # <- set your catalog
SCHEMA = "health_ops"          # <- set your schema
VOLUME = f"/Volumes/{CATALOG}/{SCHEMA}/raw"

# COMMAND ----------

# MAGIC %md
# MAGIC ## 2. Bronze — read synthetic raw CSVs (seed 42 generator output)

# COMMAND ----------

from pyspark.sql import functions as F

census = spark.read.option("header", True).csv(f"{VOLUME}/census_daily.csv")
staffing = spark.read.option("header", True).csv(f"{VOLUME}/staffing_daily.csv")
encounters = spark.read.option("header", True).csv(f"{VOLUME}/encounters.csv")
charges = spark.read.option("header", True).csv(f"{VOLUME}/charges.csv")
units = spark.read.option("header", True).csv(f"{VOLUME}/units.csv")

# HIPAA-aware guard: fail fast if any identifier-like column appears
BANNED = {"patient_name", "mrn", "ssn", "dob", "date_of_birth",
          "address", "phone", "email", "full_name"}
for df, name in [(census, "census"), (staffing, "staffing"),
                 (encounters, "encounters"), (charges, "charges")]:
    bad = BANNED & set(df.columns)
    assert not bad, f"{name} contains PHI-like columns: {bad}"

# COMMAND ----------

# MAGIC %md
# MAGIC ## 3. Silver — validated daily ops (census ⨝ staffing)

# COMMAND ----------

staff_agg = (
    staffing
    .groupBy("staff_date", "unit_id")
    .agg(F.sum("scheduled_hours").alias("scheduled_hours"),
         F.sum("worked_hours").alias("worked_hours"),
         F.sum("overtime_hours").alias("overtime_hours"),
         F.sum("agency_hours").alias("agency_hours"),
         F.sum("staff_count").alias("staff_count"))
)

unit_daily_ops = (
    census
    .join(staff_agg,
          (staff_agg.staff_date == census.census_date)
          & (staff_agg.unit_id == census.unit_id), "left")
    .withColumn("hours_per_patient_day",
                F.when(F.col("census") > 0,
                       F.round(F.col("worked_hours") / F.col("census"), 2))
                .otherwise(0))
    .withColumn("overtime_share",
                F.round(F.col("overtime_hours")
                        / F.col("worked_hours"), 4))
    .withColumn("agency_share",
                F.round(F.col("agency_hours")
                        / F.col("worked_hours"), 4))
    .filter((F.col("occupancy_rate") >= 0)
            & (F.col("occupancy_rate") <= 1))
)

unit_daily_ops.write.mode("overwrite").saveAsTable(f"{CATALOG}.{SCHEMA}.unit_daily_ops")

# COMMAND ----------

# MAGIC %md
# MAGIC ## 4. Silver — encounter charge reconciliation (Epic Clarity-style)

# COMMAND ----------

charge_agg = (
    charges
    .groupBy("encounter_id")
    .agg(F.count("charge_id").alias("charge_line_count"),
         F.round(F.sum("amount_usd"), 2).alias("charge_line_total_usd"))
)

encounter_summary = (
    encounters
    .join(charge_agg, "encounter_id", "left")
    .withColumn("charge_reconciled",
                F.abs(F.col("charge_line_total_usd")
                      - F.col("total_charge_usd")) <= 1.0)
    .withColumn("charge_per_day_usd",
                F.round(F.col("total_charge_usd")
                        / F.col("length_of_stay_days"), 2))
    .filter(F.col("length_of_stay_days") >= 1)
)

encounter_summary.write.mode("overwrite").saveAsTable(
    f"{CATALOG}.{SCHEMA}.encounter_summary")

# COMMAND ----------

# MAGIC %md
# MAGIC ## 5. Gold — marts (same grain as dbt marts; dbt is the source of
# MAGIC truth for metric definitions — see `dbt/models/marts/`)
# MAGIC
# MAGIC * `mart_unit_occupancy_daily` — bed occupancy + throughput
# MAGIC * `mart_workforce_daily` — hours by unit × role
# MAGIC * `mart_encounter_summary` — reconciled encounter charges
# MAGIC
# MAGIC Downstream: Power BI / Data Fabric semantic model and Tableau
# MAGIC Pulse metrics read these gold tables (see `dashboard/`).
