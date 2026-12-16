-- Every encounter's charge lines must reconcile to its total (±$1).
select encounter_id, total_charge_usd, charge_line_total_usd
from {{ ref('mart_encounter_summary') }}
where not charge_reconciled
