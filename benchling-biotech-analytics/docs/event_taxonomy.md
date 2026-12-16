# Event-taxonomy governance

Product behavioural data is only trustworthy if every event means the
same thing everywhere. This project governs its 14 product events the
way the Benchling posting asks for: "product/usage analytics
instrumentation and event-taxonomy governance".

## The catalog

- Machine-readable: [`taxonomy.yml`](./taxonomy.yml) — 14 events, each
  with an owner (Product or AI Platform), an `entity_type`, and a
  description.
- Enforcement source: `dbt/seeds/taxonomy_events.csv` — the same 14
  events as a dbt seed. If the YAML and the seed ever disagree, the seed
  wins (it is what the test reads) and the mismatch is a bug to fix.

Naming convention: snake_case, `<object>_<past_tense_verb>`
(`experiment_created`, `ai_result_accepted`). No camelCase, no
past/present mixing, no synonyms (`created` vs `added` are different
verbs for different objects — see the catalog).

Required properties on **every** event: `account_id`, `user_id`,
`project_id`, `entity_id`. The staging tests enforce the first two
referentially (`relationships` tests to `stg_accounts` / `stg_users`).

## Enforcement (what actually fails the build)

| Check | Where | Fails when |
| --- | --- | --- |
| `assert_events_in_taxonomy` | `dbt/tests/` (singular test) | any `event_name` in `stg_product_events` is not in the taxonomy seed |
| `relationships` on `account_id` / `user_id` | `dbt/models/staging/_staging.yml` | an event references an unknown account or user |
| `not_null` on `event_name` / `event_ts` | `dbt/models/staging/_staging.yml` | an event arrives without a name or timestamp |

All three ran in the 2026-11-30 `dbt build`: 53/53 tests passed, so the
30,000 synthetic events in this run are 100% in-taxonomy.

## Quarantine, not silent drops

Out-of-taxonomy events must be **quarantined, never silently dropped**:
dropping them hides instrumentation bugs and understates adoption. The
intended production flow (not built here — no live warehouse):

1. The ELT DAG lands raw events in `RAW.PRODUCT_EVENTS` untouched.
2. `assert_events_in_taxonomy` fails the dbt run; the DAG stops before
   `export_marts`, so no dashboard refreshes on bad data.
3. Offending rows are copied to `RAW.PRODUCT_EVENTS_QUARANTINE` with a
   `quarantine_reason` (`unknown_event_name`, `unknown_account_id`, …).
4. The owning team (Product or AI Platform, per the catalog) triages:
   a genuinely new event goes through the change process below; a
   misspelled event is fixed at the instrumentation source.

The singular test `assert_events_reference_known_accounts` surfaces the
offending rows for exactly this triage.

## Change process (adding / renaming an event)

1. Open a taxonomy change request: event name, owner, entity_type,
   required properties, and which dashboard/metric it feeds.
2. Update `docs/taxonomy.yml` **and** `dbt/seeds/taxonomy_events.csv`
   in the same PR — one without the other is a failed review.
3. If the event feeds a mart or metric, update the model + the semantic
   layer in the same PR (no orphan events).
4. Never rename an event in place: ship the new name, dual-emit both
   names for one release cycle, then deprecate the old name. Renames
   silently break every downstream `WHERE event_name = ...`.
5. `dbt build` must pass before merge — the taxonomy test is the gate.
