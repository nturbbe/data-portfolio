{% docs account_id %}
Unique identifier for a customer account. Primary key of stg_accounts.
{% enddocs %}

{% docs event_name %}
Product event name. Must be one of the approved events in
docs/taxonomy.yml (and the taxonomy_events seed). New events require a
taxonomy change request — see docs/event_taxonomy.md.
{% enddocs %}

{% docs eval_pass %}
Whether an AI agent run passed its automated evaluation (grounded-output
check + format check). Synthetic in this repo; in production this would
come from the LLM-observability eval harness.
{% enddocs %}
