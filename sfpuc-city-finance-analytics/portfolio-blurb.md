# Portfolio blurb — SFPUC City Finance Analytics

**SIDE PROJECT — SYNTHETIC DATA.** A dbt + DuckDB financial-analytics
pipeline for a fictional city utility (City of Aldervale, FY2026), built to
demonstrate senior financial-application data work. Synthetic fund-accounting
data only — six funds, six departments, eleven budget lines, twelve capital
projects, ten grants, and sixty purchase orders, all generated deterministically
(seed 42). Nothing here is real government data or work experience.

The pipeline runs staging → intermediate → five marts: budget vs actual with
variance flags, capital-project spend tracking, grant utilization, vendor
payment summaries, and fund-balance roll-forwards. On the measured run,
dbt build passed 77/77 (19 models, 58 data tests), the pytest reconciliation
suite passed 14/14, and all six financial controls passed — including fund
balances reconciling 6/6 and raw actuals tying to the mart total to $0.00.
The headline numbers are $80.2M revised budget against $74.4M actual
(92.8% utilization), $33.7M spent of a $40.0M capital program, and $14.9M
drawn of $19.0M in grants.

What makes it a controls project, not just a reporting one, is the exception
detection: the generator seeds four deliberate breaks — two overpaid purchase
orders, one over-drawn grant, one over-budget capital project — and the
controls find exactly those four, no more and no fewer, with the overpayments
totaling $94,636.74. A Power BI-style dashboard spec lays out the four
reporting pages with every figure taken from the measured mart outputs.
