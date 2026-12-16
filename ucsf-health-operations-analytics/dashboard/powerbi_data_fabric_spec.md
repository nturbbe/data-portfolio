# Power BI / Microsoft Data Fabric Monitoring Spec

> Spec for a semantic model + report built on the dbt marts in this
> project. The metrics below are **measured from the actual mart
> outputs** (`outputs/dashboard_data.json`, 90 days 2026-09-01–
> 2026-11-29, synthetic data). No live Power BI service was used to
> publish this report in this project — this is a build spec with
> real computed values.

## Source (Data Fabric)
- **Lakehouse / Warehouse tables**: `mart_unit_occupancy_daily`,
  `mart_workforce_daily`, `mart_encounter_summary` (gold layer;
  produced by dbt on DuckDB locally, by the Databricks notebook's
  gold step on a Fabric/Databricks workspace).
- **Semantic model**: one model, `HealthOps`, with relationships
  `mart_unit_occupancy_daily[unit_id] → dim_unit[unit_id]` (dim built
  from `units.csv`), date table `dim_date` (2026-09-01–2026-11-29).
- **Refresh**: daily, after the dbt build; incremental on `ops_date`.

## Measures (DAX) — definitions mirror the dbt marts
| Measure | DAX | Measured value (90 days) |
|---|---|---|
| Avg Occupancy % | `AVERAGE(mart_unit_occupancy_daily[occupancy_rate])` | **74.01%** |
| Max Occupancy % | `MAX(mart_unit_occupancy_daily[occupancy_rate])` | **87.5%** |
| Patient Days | `SUM(mart_unit_occupancy_daily[census])` | **15,188** |
| Admissions | `SUM(mart_unit_occupancy_daily[admissions])` | **2,581** |
| Discharges | `SUM(mart_unit_occupancy_daily[discharges])` | **2,597** |
| Worked Hours | `SUM(mart_workforce_daily[worked_hours])` | **158,634.8** |
| Overtime Share | `DIVIDE(SUM(overtime_hours), SUM(worked_hours))` | **4.76%** |
| Agency Hours | `SUM(mart_workforce_daily[agency_hours])` | **6,438.3** |
| Hours / Patient Day | `DIVIDE([Worked Hours], [Patient Days])` | **10.44** |
| Avg Length of Stay | `AVERAGE(mart_encounter_summary[length_of_stay_days])` | **3.28 days** |
| Total Charges | `SUM(mart_encounter_summary[total_charge_usd])` | **$45,328,143.69** |
| Avg Charge / Encounter | `AVERAGE(mart_encounter_summary[total_charge_usd])` | **$15,109.38** |
| Charge Reconciliation Rate | `DIVIDE(COUNTROWS(FILTER(...[charge_reconciled]=TRUE())), COUNTROWS(...))` | **100% (3,000/3,000)** |

## Pages
1. **Bed Operations** — occupancy by unit (bar; ED highest at
   80.56%, Oncology lowest at 68.08%), occupancy trend by day,
   admissions vs discharges.
2. **Workforce** — worked hours by role (RN 76,520.1 h — largest),
   overtime share by unit, agency hours trend.
3. **Revenue Cycle** — charges by payer (Medicare 996 encounters,
   avg LOS 3.11 d; Commercial 954, avg LOS 3.38 d), avg charge by
   diagnosis group, reconciliation rate KPI (target 100%).
4. **Data Quality** — dbt test pass rate (46/46), row counts vs
   source, last refresh timestamp.

## Alerts (Fabric data alerts / Power BI goals)
- Occupancy > 90% on any unit-day → alert (never triggered in the
  synthetic 90 days; max observed 87.5%).
- Overtime share > 8% in a week → alert (observed 4.76% overall).
- Charge reconciliation rate < 100% → alert (observed 100%).
- dbt test failure or 0-row source → refresh failure alert.

## Governance
Row-level security by unit for unit managers; encounter-level mart
is reconciliation-only and excluded from the published semantic
model's dashboard visuals (aggregates only — see
`docs/data_governance_hipaa.md`).
