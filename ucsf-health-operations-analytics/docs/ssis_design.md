# SSIS Design — Health Operations Nightly Load (DESIGN ONLY)

> **DESIGN ONLY — NOT EXECUTED.** SSIS cannot run on Linux, and no
> Windows/SQL Server instance was available for this project. This
> document is a design artifact showing SSIS package design for the
> UCSF Data Engineer (EIA Job 6939) skill gap. Never cite it as a run.

## Purpose
Nightly load of synthetic Epic Clarity-style extracts (census,
staffing, encounters, charges) into a SQL Server staging schema,
then into the curated operations warehouse that feeds the dbt marts
and the Power BI / Tableau Pulse metrics.

## Packages

### 1. `Load_Clarity_Extracts.dtsx` — Control Flow
1. **Execute SQL Task — Truncate staging**: `TRUNCATE TABLE stg.*`
   (staging tables only; curated tables are never truncated).
2. **Sequence Container — Flat File Sources** (one Data Flow per file):
   - `census_daily.csv`, `staffing_daily.csv`, `encounters.csv`,
     `charges.csv`, `units.csv`
   - Flat File Connection Manager: comma-delimited, header row,
     code page 65001 (UTF-8), text-qualified.
3. **Execute SQL Task — Row-count audit**: insert source row counts
   into `audit.load_log`; fail the package if any source has 0 rows.
4. **Execute SQL Task — Reconciliation check**: compare
   `SUM(charge lines)` vs `encounter.total_charge_usd` per encounter;
   write mismatches (> $1) to `audit.reconciliation_exceptions`.
   Package fails if mismatch count > 0 (configurable threshold).

### 2. Data Flow per source (example: encounters)
```
Flat File Source (encounters.csv)
  → Derived Column: cast admit/discharge to DT_DATE,
    LOS = DATEDIFF("day", admit, discharge)
  → Lookup (unit_id → dim_unit, full cache; redirect no-match rows)
  → Conditional Split: LOS < 1 OR discharge < admit → error output
  → OLE DB Destination (stg.encounters, fast load, table lock)
Error output → Flat File Destination (audit/error_rows_*.csv)
  + Row Count → audit variable
```

### 3. Transforms used
| Transform | Purpose |
|---|---|
| Derived Column | Type casts, LOS, charge-per-day |
| Lookup | unit_id → dim_unit (no-match → error file, not silent drop) |
| Conditional Split | Business-rule validation (LOS ≥ 1, occupancy ∈ [0,1], amounts ≥ 0) |
| Aggregate | Staffing hours summed to unit-day grain |
| Merge Join (sorted) | Census ⨝ staffing on (date, unit_id) |
| OLE DB Command | Slowly-changing update of `dim_unit` (Type 1) |

## Error handling
- Every Data Flow has a configured error output: failed rows go to
  `audit/error_rows_<source>_<yyyymmdd>.csv` with ErrorCode /
  ErrorColumn captured; the package continues loading good rows.
- **Event handlers**: OnError → send-mail task to the on-call data
  engineer + write to `audit.package_errors`; OnWarning → log only.
- **Checkpoints**: enabled (`CheckpointUsage = IfExists`,
  `SaveCheckpoints = True`) so a failed nightly run restarts at the
  failed container, not from scratch.
- **Transactions**: staging load runs in one transaction per source;
  curated-table promotion runs only after all sources pass audit.

## Logging & auditing
- SSIS catalog logging (SSISDB) at Basic level + custom
  `audit.load_log` rows: package, start/end, source rows, loaded
  rows, error rows, reconciliation mismatches.
- Row-count assertions in the control flow (source ≠ 0; loaded =
  source − error rows) — mismatch fails the package.

## Deployment
- Project deployment model to SSISDB; environment variables for
  server / database / file share (never hard-coded, never in the
  package). SQL Agent job `HealthOps_Nightly_Load`, 02:00 daily,
  retry once after 15 min; failure pages on-call.

## What the equivalent actually-run pipeline is
The same transforms (validation, census ⨝ staffing, charge
reconciliation) are implemented and **actually executed** in
`scripts/spark_pipeline.py` (Spark-equivalent local run) and in the
dbt models (`dbt/models/`), with real pass counts in the README.
This SSIS document is the design for how the same load would be
built in SSIS on SQL Server.
