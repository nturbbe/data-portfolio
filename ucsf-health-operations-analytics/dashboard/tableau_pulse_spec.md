# Tableau Pulse Metrics & Alerts Spec

> Spec for Tableau Pulse metrics built on the dbt marts in this
> project. Metric values below are **measured from the actual mart
> outputs** (`outputs/dashboard_data.json`, 90 days 2026-09-01–
> 2026-11-29, synthetic data). No live Tableau Cloud/Pulse
> deployment was used — this is a build spec with real computed
> values.

## Data source
Published data source `HealthOps_Marts` (extract, daily refresh
after the dbt build) with three tables:
`mart_unit_occupancy_daily`, `mart_workforce_daily`,
`mart_encounter_summary`, joined on `unit_id` / date.

## Pulse metrics (definition + measured baseline)
| # | Metric | Definition | Baseline (90 d) | Insight direction |
|---|---|---|---|---|
| 1 | Bed Occupancy Rate | AVG(occupancy_rate), daily, by unit | **74.01%** avg; **87.5%** max | ↑ = capacity pressure |
| 2 | Patient Days | SUM(census), weekly | **15,188** total | volume |
| 3 | Admissions | SUM(admissions), weekly | **2,581** total | volume |
| 4 | Overtime Share | SUM(overtime_hours)/SUM(worked_hours) | **4.76%** | ↑ = staffing strain |
| 5 | Agency Hours | SUM(agency_hours), weekly | **6,438.3** total | ↑ = reliance on agency |
| 6 | Hours per Patient Day | SUM(worked_hours)/SUM(census) | **10.44** | staffing intensity |
| 7 | Average Length of Stay | AVG(length_of_stay_days) | **3.28 days** | ↑ = throughput / case mix |
| 8 | Total Charges | SUM(total_charge_usd) | **$45,328,143.69** | revenue-cycle volume |
| 9 | Avg Charge / Encounter | AVG(total_charge_usd) | **$15,109.38** | case-mix / charge capture |
| 10 | Charge Reconciliation Rate | reconciled / all encounters | **100% (3,000/3,000)** | data-quality KPI |

## Unit spotlights (from the marts)
- Highest occupancy: **Emergency Department, 80.56%** avg.
- Lowest occupancy: **Oncology, 68.08%** avg.
- Largest workforce: **RN, 76,520.1 worked hours** (of 158,634.8 total).
- Longest avg LOS by diagnosis group: **DXG-CARD, 3.53 days**;
  shortest: **DXG-ONC, 3.06 days**.
- Largest payer cohort: **Medicare, 996 encounters**, avg LOS 3.11 d,
  avg charge $14,385.52.

## Pulse alert rules (followers: ops + workforce leads)
| Condition | Threshold | Why |
|---|---|---|
| Occupancy Rate (any unit, daily) | > 90% | Capacity / diversion risk |
| Overtime Share (weekly) | > 8% | Burnout / cost signal |
| Agency Hours (weekly) | +20% vs prior 4-week avg | Agency dependence |
| Avg LOS (weekly) | +10% vs prior 4-week avg | Throughput / discharge delays |
| Charge Reconciliation Rate | < 100% | Revenue-cycle data quality |
| Admissions (weekly) | −15% vs prior 4-week avg | Volume drop / data gap |

None of the thresholds were breached in the synthetic 90-day window
except as noted: max occupancy 87.5% (< 90%), overtime 4.76%
(< 8%), reconciliation 100% — so the alert rules are defined and
testable, with zero false positives on this data.

## Natural-language follow-ups (Pulse Q&A)
- "Which unit had the highest occupancy last week?"
- "How did RN overtime change this month?"
- "What is the average length of stay by payer?"
All answerable from the three marts without new modeling.
