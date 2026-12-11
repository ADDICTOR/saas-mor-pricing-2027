# SaaS Merchant of Record (MoR) Pricing Dataset & CLI (2026–2027)

[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE)
[![Python 3.9+](https://img.shields.io/badge/python-3.9+-brightgreen.svg)](mor_cost_cli.py)
[![Live Calculator](https://img.shields.io/badge/Live%20Calculator-calcmor.com-indigo.svg)](https://calcmor.com)

Machine-readable JSON dataset and zero-dependency Python CLI modeling **real-world effective take-home MRR** across 9 SaaS Merchant of Record (MoR) and payment stacks ahead of two critical 2027 milestones:

1. **Lemon Squeezy Shutdown (`2027-03-31`)**: New registrations closed Nov 16, 2026; renewals and checkouts permanently stop March 31, 2027.
2. **Stripe Managed Payments Promo Cliff (`2027-12-01`)**: Migrating Lemon Squeezy stores pay a 1.5% MoR promo until Dec 1, 2027, when fees jump **+2.0% to 3.5% + standard Stripe processing** (6.4% domestic / 7.9%+ international).

> **Interactive Web Suite (free, 100% client-side, zero login)**: **[https://calcmor.com](https://calcmor.com)**
> - Lemon Squeezy Shutdown Migration Planner: **[calcmor.com/calculators/lemon-squeezy-shutdown-migration/](https://calcmor.com/calculators/lemon-squeezy-shutdown-migration/)**
> - Paddle vs Polar Pro Head-to-Head: **[calcmor.com/compare/paddle-vs-polar-pro/](https://calcmor.com/compare/paddle-vs-polar-pro/)**
> - Static JSON Feed: **[calcmor.com/mor-pricing-2026-12.json](https://calcmor.com/mor-pricing-2026-12.json)**
> - Sister Project (LLM API & GPU VRAM Pricing): **[calctokens.com](https://calctokens.com)** ([ADDICTOR/llm-api-pricing-2027](https://github.com/ADDICTOR/llm-api-pricing-2027))

---

## 2026–2027 Effective Rate Snapshot (`$10,000 MRR`, `$29 AOV`, `45% Non-US`, `15% PayPal`)

| Platform | Category | Headline Rate | Hidden / Stacked Fees Modeled | Effective Rate | Net Take-Home / mo | PayPal | License Keys |
| :--- | :--- | :--- | :--- | ---: | ---: | :---: | :---: |
| **Stripe DIY** *(+ Billing + Tax)* | Processor *(No MoR)* | 2.9% + $0.30 | +0.5% Tax, +0.7% Billing, +1.5% intl, +1.0% FX *(you file VAT)* | **6.03%** | $9,397 | Yes | No |
| **Polar.sh Pro ($20/mo)** | MoR | 3.8% + $0.40 | $20/mo plan + 1.5% non-US cards | **6.05%** | $9,395 | No | Yes |
| **Creem** | MoR | 3.9% + $0.40 | 0% intl, **1% (min $7) payout fee** | **6.23%** | $9,377 | No | Yes |
| **Stripe Managed Payments *(Promo)*** | MoR | 4.4% + $0.30 | +1.5% intl + 1.0% FX *(until Nov 30, 2027)* | **6.33%** | $9,367 | No | No |
| **Polar.sh Growth ($100/mo)** | MoR | 3.6% + $0.35 | $100/mo plan + 1.5% non-US cards | **6.48%** | $9,352 | No | Yes |
| **Paddle** | MoR | **5.0% + $0.50** | **0% intl, 0% sub, 0% PayPal, 0% payout** | **6.72%** | $9,328 | Yes | No |
| **Dodo Payments** | MoR | 4.0% + $0.40 | +1.5% intl, +0.5% sub, +3.0% PayPal, $5 payout <$1K | **7.00%** | $9,300 | Yes | Yes |
| **Polar.sh Starter ($0/mo)** | MoR | 5.0% + $0.50 | +1.5% non-US cards | **7.40%** | $9,260 | No | Yes |
| **FastSpring *(Benchmark)*** | MoR | 5.9% + $0.50 | Enterprise benchmark (negotiable at $500K+ ARR) | **7.62%** | $9,238 | Yes | Yes |
| **Stripe Managed Payments *(Post-Cliff)*** | MoR | **6.4% + $0.30** | **Dec 1, 2027 cliff (+2.0% jump)** + intl/FX | **8.33%** | **$9,167** | No | No |

---

## Quick Start (Zero Dependencies, Python 3.9+)

```bash
# Default $10K MRR ($29 AOV, 45% non-US, 15% PayPal)
python3 mor_cost_cli.py

# Simulate Stripe Managed Payments AFTER the Dec 1, 2027 promo cliff
python3 mor_cost_cli.py --mrr 10000 --aov 29 --intl 45 --paypal 15 --post-cliff

# Filter to true MoRs with native PayPal support, JSON output for CI/spreadsheets
python3 mor_cost_cli.py --mrr 25000 --aov 49 --intl 60 --paypal 25 --only-mor --paypal-only --json

# Run full test suite
python3 -m unittest discover -s tests -v
```

### Direct JSON Fetch (Raw GitHub or Static CDN)

```bash
# Via CalcMoR static edge JSON feed
curl -s https://calcmor.com/mor-pricing-2026-12.json | jq '.platforms[] | {slug, base_pct, fixed_usd, intl_extra_pct}'

# Via GitHub Raw
curl -s https://raw.githubusercontent.com/ADDICTOR/saas-mor-pricing-2027/main/data/mor-pricing-2026-12.json | jq .
```

---

## Repository Structure

```text
.
├── data/
│   └── mor-pricing-2026-12.json   # Verified 2026-12 fee & feature matrix (9 platforms)
├── mor_cost_cli.py                # Zero-dependency CLI & importable fee engine
├── tests/
│   └── test_mor_pricing.py        # Unit tests covering breakevens, cliffs, & payout fees
├── LICENSE                        # MIT License
└── README.md
```

## Contributing Pricing Updates

MoR pricing changes frequently. Pull requests updating `data/mor-pricing-2026-12.json` with an official vendor pricing page link are welcome — please run `python3 -m unittest discover -s tests -v` before opening a PR.

## License

MIT — free to embed in SaaS finance sheets, billing benchmarks, and migration tools.
