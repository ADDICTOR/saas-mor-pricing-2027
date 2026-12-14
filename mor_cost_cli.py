#!/usr/bin/env python3
"""Zero-dependency 2026-2027 SaaS Merchant of Record (MoR) Fee & Migration CLI.

Models real-world effective take-home MRR across Paddle, Polar.sh (Starter/Pro/Growth),
Creem, Dodo Payments, Stripe Managed Payments (including the Dec 1, 2027 promo cliff),
Stripe DIY (+ Billing + Tax), and FastSpring.

Live interactive calculator: https://calcmor.com
"""

from __future__ import annotations

import argparse
import json
import math
import sys
from pathlib import Path
from typing import Any


def _require_finite(name: str, value: float, min_val: float, max_val: float | None = None) -> float:
    v = float(value)
    if not math.isfinite(v):
        raise ValueError(f"{name} must be a finite number (got {value!r}).")
    if v < min_val:
        raise ValueError(f"{name} must be >= {min_val} (got {v}).")
    if max_val is not None and v > max_val:
        raise ValueError(f"{name} must be <= {max_val} (got {v}).")
    return v

DATA_PATH = Path(__file__).resolve().parent / "data" / "mor-pricing-2026-12.json"


def load_dataset(path: Path = DATA_PATH) -> dict[str, Any]:
    return json.loads(path.read_text(encoding="utf-8"))


def calculate_platform_fee(
    platform: dict[str, Any],
    mrr: float = 10000.0,
    aov: float = 29.0,
    intl_pct: float = 45.0,
    paypal_pct: float = 15.0,
    is_subscription: bool = True,
    post_cliff: bool = False,
    include_payout: bool = True,
) -> dict[str, Any]:
    """Compute exact monthly fees, signed net MRR, and effective percentage for one platform."""
    mrr = _require_finite("mrr", mrr, 0.0)
    aov = _require_finite("aov", aov, 1.0)
    intl_pct = _require_finite("intl_pct", intl_pct, 0.0, 100.0)
    paypal_pct = _require_finite("paypal_pct", paypal_pct, 0.0, 100.0)
    tx_count = (mrr / aov) if mrr > 0.0 else 0.0

    base_pct = (
        float(platform["post_cliff_base_pct"])
        if post_cliff and platform.get("slug") == "stripe-managed-payments" and platform.get("post_cliff_base_pct")
        else float(platform["base_pct"])
    )
    intl_frac = intl_pct / 100.0
    pp_frac = paypal_pct / 100.0

    intl_eff = intl_frac * (float(platform["intl_extra_pct"]) + float(platform["fx_extra_pct"]) * 0.5)
    sub_eff = float(platform["sub_extra_pct"]) if is_subscription else 0.0
    pp_eff = (pp_frac * float(platform["paypal_extra_pct"])) if platform.get("supports_paypal") else 0.0

    pct_fee = mrr * (base_pct + intl_eff + sub_eff + pp_eff) / 100.0
    fixed_fee = tx_count * float(platform["fixed_usd"])
    plan_fee = float(platform.get("monthly_fee", 0.0))
    after_tx = max(0.0, mrr - pct_fee - fixed_fee - plan_fee)

    payout_fee = 0.0
    if include_payout and after_tx > 0.0:
        if platform.get("slug") == "dodo-payments":
            payout_fee = 5.0 if after_tx < 1000.0 else 0.0
        elif float(platform.get("payout_pct", 0.0)) > 0 or float(platform.get("payout_min_usd", 0.0)) > 0:
            payout_fee = max(
                float(platform.get("payout_min_usd", 0.0)),
                after_tx * (float(platform.get("payout_pct", 0.0)) / 100.0),
            )

    total_fee = pct_fee + fixed_fee + plan_fee + payout_fee
    net_mrr = mrr - total_fee
    eff_pct = round((total_fee / mrr) * 100.0, 2) if mrr > 0.0 else None

    return {
        "slug": platform["slug"],
        "name": platform["name"],
        "short_name": platform["short_name"],
        "category": platform["category"],
        "handles_global_tax": bool(platform["handles_global_tax"]),
        "supports_paypal": bool(platform["supports_paypal"]),
        "supports_license_keys": bool(platform["supports_license_keys"]),
        "tx_count": round(tx_count, 2),
        "base_pct": round(base_pct, 2),
        "pct_fee": round(pct_fee, 2),
        "fixed_fee": round(fixed_fee, 2),
        "plan_fee": round(plan_fee, 2),
        "payout_fee": round(payout_fee, 2),
        "total_fee": round(total_fee, 2),
        "net_mrr": round(net_mrr, 2),
        "eff_pct": eff_pct,
    }


def rank_platforms(
    dataset: dict[str, Any],
    mrr: float = 10000.0,
    aov: float = 29.0,
    intl_pct: float = 45.0,
    paypal_pct: float = 15.0,
    is_subscription: bool = True,
    post_cliff: bool = False,
    include_payout: bool = True,
    only_mor: bool = False,
    require_paypal: bool = False,
    require_licenses: bool = False,
) -> list[dict[str, Any]]:
    results = []
    for p in dataset["platforms"]:
        if only_mor and not p.get("handles_global_tax"):
            continue
        if require_paypal and not p.get("supports_paypal"):
            continue
        if require_licenses and not p.get("supports_license_keys"):
            continue
        results.append(
            calculate_platform_fee(
                p,
                mrr=mrr,
                aov=aov,
                intl_pct=intl_pct,
                paypal_pct=paypal_pct,
                is_subscription=is_subscription,
                post_cliff=post_cliff,
                include_payout=include_payout,
            )
        )
    results.sort(key=lambda r: r["total_fee"])
    return results


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Compare 2026-2027 SaaS Merchant of Record fees (Lemon Squeezy shutdown & Stripe cliff)."
    )
    parser.add_argument("--mrr", type=float, default=10000.0, help="Monthly gross revenue in USD (default: 10000)")
    parser.add_argument("--aov", type=float, default=29.0, help="Average order value in USD (default: 29)")
    parser.add_argument("--intl", type=float, default=45.0, help="Non-US international card share %% (default: 45)")
    parser.add_argument("--paypal", type=float, default=15.0, help="PayPal checkout share %% (default: 15)")
    parser.add_argument("--one-time", action="store_true", help="Model one-time purchases instead of subscriptions")
    parser.add_argument(
        "--post-cliff",
        action="store_true",
        help="Model Stripe Managed Payments after Dec 1, 2027 promo expiry (1.5%% -> 3.5%% MoR surcharge)",
    )
    parser.add_argument("--no-payout", action="store_true", help="Exclude payout withdrawal fees")
    parser.add_argument("--only-mor", action="store_true", help="Only show true Merchant of Record platforms")
    parser.add_argument("--paypal-only", action="store_true", help="Only show platforms supporting PayPal")
    parser.add_argument("--licenses-only", action="store_true", help="Only show platforms with native license keys")
    parser.add_argument("--json", action="store_true", help="Output machine-readable JSON")
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    try:
        _require_finite("--mrr", args.mrr, 0.0)
        _require_finite("--aov", args.aov, 1.0)
        _require_finite("--intl", args.intl, 0.0, 100.0)
        _require_finite("--paypal", args.paypal, 0.0, 100.0)
    except ValueError as exc:
        print(f"INVALID INPUT: {exc}", file=sys.stderr)
        return 2
    dataset = load_dataset()
    ranked = rank_platforms(
        dataset,
        mrr=args.mrr,
        aov=args.aov,
        intl_pct=args.intl,
        paypal_pct=args.paypal,
        is_subscription=not args.one_time,
        post_cliff=args.post_cliff,
        include_payout=not args.no_payout,
        only_mor=args.only_mor,
        require_paypal=args.paypal_only,
        require_licenses=args.licenses_only,
    )

    if args.json:
        print(
            json.dumps(
                {
                    "as_of": dataset["as_of"],
                    "inputs": {
                        "mrr": args.mrr,
                        "aov": args.aov,
                        "intl_pct": args.intl,
                        "paypal_pct": args.paypal,
                        "is_subscription": not args.one_time,
                        "post_cliff": args.post_cliff,
                        "include_payout": not args.no_payout,
                    },
                    "results": ranked,
                },
                indent=2,
                allow_nan=False,
            )
        )
        return 0

    mode = "Post Dec 1, 2027 Cliff" if args.post_cliff else "2026-2027 Promo Period"
    print(
        f"CalcMoR 2027 Fee Ranking | MRR=${args.mrr:,.0f} AOV=${args.aov:,.2f} "
        f"Intl={args.intl:.0f}% PayPal={args.paypal:.0f}% | {mode}"
    )
    print("-" * 92)
    print(f"{'Platform':<34} {'Type':<9} {'Fee/mo':>10} {'Eff %':>7} {'Net MRR':>11} {'PayPal':>7} {'Keys':>6}")
    print("-" * 92)
    for r in ranked:
        eff_str = f"{r['eff_pct']:>6.2f}%" if r["eff_pct"] is not None else "    N/A"
        net_str = f"-${abs(r['net_mrr']):,.2f}" if r["net_mrr"] < 0 else f"${r['net_mrr']:,.2f}"
        print(
            f"{r['name']:<34} {r['category']:<9} ${r['total_fee']:>9,.2f} {eff_str} "
            f"{net_str:>11} {'Yes' if r['supports_paypal'] else 'No':>7} "
            f"{'Yes' if r['supports_license_keys'] else 'No':>6}"
        )
    if len(ranked) >= 2:
        spread_yr = (ranked[-1]["total_fee"] - ranked[0]["total_fee"]) * 12
        print("-" * 92)
        print(
            f"Lowest fee: {ranked[0]['short_name']} (${ranked[0]['total_fee']:,.2f}/mo) | "
            f"Annual spread vs {ranked[-1]['short_name']}: ${spread_yr:,.0f}/yr"
        )
        if args.paypal > 0 and not ranked[0]["supports_paypal"] and not args.paypal_only:
            print(
                f"Note: {ranked[0]['short_name']} does not support native PayPal (pass --paypal-only to exclude incompatible platforms)."
            )
        print("Interactive calculator & migration guides: https://calcmor.com")
    return 0


if __name__ == "__main__":
    sys.exit(main())
