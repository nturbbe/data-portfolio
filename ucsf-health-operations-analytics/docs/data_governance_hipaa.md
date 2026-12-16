# Data Governance & HIPAA-Aware Handling (synthetic data)

> All data in this project is **synthetic** (seed 42). No real patients,
> no real PHI, no production extracts. The controls below describe how
> the same pipeline would handle real Epic Clarity data — and the
> guardrails that are actually enforced on the synthetic data here.

## What is NOT in this project (by design)
- No patient names, MRNs, SSNs, dates of birth, addresses, phone
  numbers, or email addresses — in any file, model, or output.
- No real diagnosis codes (ICD) — only synthetic groups (`DXG-CARD`,
  `DXG-RESP`, …). No real procedure codes.
- No dates that could identify a person; encounter dates are
  synthetic and aggregated to the day in marts.

## Controls actually implemented here
1. **PHI-column guard** — `scripts/spark_pipeline.py`
   (`validate_no_phi`) and the Databricks notebook fail fast if any
   identifier-like column appears in a source file. Covered by
   `tests/test_pipeline.py::test_no_phi_columns`.
2. **Synthetic-ID discipline** — encounters are `ENC-000001…`,
   charges `CHG-…`; nothing joins to a real identity system.
3. **Minimum-aggregation rule** — BI specs report unit/day and
   role/day aggregates only; no encounter-level rows leave the
   warehouse for dashboards (encounter mart exists for
   reconciliation auditing, not for dashboarding).
4. **Access pattern (for a real deployment)** — role-based access:
   operations analysts see aggregated marts; encounter-level detail
   only for the reconciliation role; no direct raw-table access for
   dashboard users. Audit logging on every mart query (in a real
   deployment; not applicable to this local DuckDB run).

## If this were real Clarity data
- Data would arrive via a governed extract with a BAA-covered
  pipeline, de-identified or limited-data-set handling, and
  minimum-necessary column selection at the source.
- Direct identifiers would be hashed/tokenized before landing;
  dates would be shifted per patient under an approved protocol.
- Retention: raw extracts purged after the curated load + audit
  window; no PHI in dbt `target/` artifacts, logs, or BI caches.
- None of that is needed here because the data is synthetic — but
  the pipeline is written so the same guards apply if a real source
  were ever connected.
