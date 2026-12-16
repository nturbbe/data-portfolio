# Synthetic data — read before use

All files in `data/raw/` are **synthetic, generated from seed 42** by
`scripts/generate_synthetic_data.py`. Fictional merchants and customers
only. Card values are fake tokens (`tok_<brand>_<digits>`) with
Stripe's published test-card last-4 values (4242 / 5555 / 0005 / 1117)
— no real card numbers, no real PANs, no real people.

Regenerate deterministically with:

```bash
.venv/bin/python scripts/generate_synthetic_data.py
```

Row counts from the 2026-11-30 run: merchants 25, customers 2,000,
payments 12,344, refunds 538, disputes 166.
