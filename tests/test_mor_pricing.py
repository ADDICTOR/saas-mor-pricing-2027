"""Unit tests for the 2026-2027 SaaS Merchant of Record pricing dataset & CLI."""

import json
import subprocess
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

import mor_cost_cli as cli  # noqa: E402


class TestMoRPricingDataset(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.dataset = cli.load_dataset()
        cls.by_slug = {p["slug"]: p for p in cls.dataset["platforms"]}

    def test_dataset_schema_and_count(self) -> None:
        self.assertEqual(self.dataset["currency"], "USD")
        self.assertEqual(self.dataset["lemon_squeezy_shutdown_date"], "2027-03-31")
        self.assertEqual(self.dataset["stripe_mor_promo_expiry_date"], "2027-12-01")
        self.assertEqual(len(self.dataset["platforms"]), 9)
        required = {
            "slug",
            "name",
            "short_name",
            "category",
            "monthly_fee",
            "base_pct",
            "fixed_usd",
            "intl_extra_pct",
            "fx_extra_pct",
            "sub_extra_pct",
            "paypal_extra_pct",
            "payout_pct",
            "payout_min_usd",
            "supports_paypal",
            "supports_license_keys",
            "handles_global_tax",
            "official_url",
        }
        for p in self.dataset["platforms"]:
            self.assertTrue(required.issubset(p.keys()), f"Missing keys in {p.get('slug')}")

    def test_paddle_flat_rate_has_zero_surcharges(self) -> None:
        res = cli.calculate_platform_fee(
            self.by_slug["paddle"], mrr=10000, aov=29, intl_pct=60, paypal_pct=30, is_subscription=True
        )
        # 5% of $10,000 ($500) + (10000/29)*$0.50 ($172.41) = $672.41
        self.assertAlmostEqual(res["total_fee"], 672.41, places=2)
        self.assertAlmostEqual(res["eff_pct"], 6.72, places=2)
        self.assertEqual(res["payout_fee"], 0.0)

    def test_polar_pro_beats_starter_at_10k_mrr(self) -> None:
        starter = cli.calculate_platform_fee(self.by_slug["polar-starter"], mrr=10000, aov=29, intl_pct=45)
        pro = cli.calculate_platform_fee(self.by_slug["polar-pro"], mrr=10000, aov=29, intl_pct=45)
        self.assertLess(pro["total_fee"], starter["total_fee"])
        annual_savings = (starter["total_fee"] - pro["total_fee"]) * 12
        self.assertGreater(annual_savings, 1500)

    def test_stripe_managed_payments_dec_2027_cliff(self) -> None:
        promo = cli.calculate_platform_fee(
            self.by_slug["stripe-managed-payments"], mrr=10000, aov=29, intl_pct=45, post_cliff=False
        )
        cliff = cli.calculate_platform_fee(
            self.by_slug["stripe-managed-payments"], mrr=10000, aov=29, intl_pct=45, post_cliff=True
        )
        # Exact +2.0% of $10,000 = +$200/mo jump when 1.5% promo expires to 3.5%
        self.assertAlmostEqual(cliff["total_fee"] - promo["total_fee"], 200.0, places=2)
        self.assertAlmostEqual(cliff["eff_pct"], 8.33, places=2)

    def test_creem_payout_fee_included(self) -> None:
        with_payout = cli.calculate_platform_fee(self.by_slug["creem"], mrr=10000, aov=29, include_payout=True)
        no_payout = cli.calculate_platform_fee(self.by_slug["creem"], mrr=10000, aov=29, include_payout=False)
        self.assertGreater(with_payout["payout_fee"], 90.0)
        self.assertEqual(no_payout["payout_fee"], 0.0)

    def test_dodo_stacked_surcharges_and_small_payout(self) -> None:
        small = cli.calculate_platform_fee(
            self.by_slug["dodo-payments"], mrr=500, aov=25, intl_pct=50, paypal_pct=20, is_subscription=True
        )
        large = cli.calculate_platform_fee(
            self.by_slug["dodo-payments"], mrr=5000, aov=25, intl_pct=50, paypal_pct=20, is_subscription=True
        )
        self.assertEqual(small["payout_fee"], 5.0)
        self.assertEqual(large["payout_fee"], 0.0)

    def test_ranking_and_cli_json_output(self) -> None:
        ranked_mor = cli.rank_platforms(self.dataset, only_mor=True, require_paypal=True)
        self.assertTrue(all(r["handles_global_tax"] and r["supports_paypal"] for r in ranked_mor))
        self.assertGreaterEqual(len(ranked_mor), 3)

        out = subprocess.check_output(
            [sys.executable, str(ROOT / "mor_cost_cli.py"), "--mrr", "10000", "--aov", "29", "--post-cliff", "--json"],
            text=True,
        )
        payload = json.loads(out)
        self.assertEqual(len(payload["results"]), 9)
        fees = [r["total_fee"] for r in payload["results"]]
        self.assertEqual(fees, sorted(fees))

    def test_zero_mrr_negative_net_and_nonfinite_rejection(self) -> None:
        paddle_zero = cli.calculate_platform_fee(self.by_slug["paddle"], mrr=0, aov=10, intl_pct=0, paypal_pct=0)
        self.assertEqual(paddle_zero["net_mrr"], 0.0)
        self.assertIsNone(paddle_zero["eff_pct"])

        growth_zero = cli.calculate_platform_fee(self.by_slug["polar-growth"], mrr=0, aov=10, intl_pct=0, paypal_pct=0)
        self.assertEqual(growth_zero["net_mrr"], -100.0)
        self.assertIsNone(growth_zero["eff_pct"])

        growth_loss = cli.calculate_platform_fee(self.by_slug["polar-growth"], mrr=100, aov=1, intl_pct=0, paypal_pct=0)
        self.assertAlmostEqual(growth_loss["total_fee"], 138.60, places=2)
        self.assertAlmostEqual(growth_loss["net_mrr"], -38.60, places=2)

        for bad in (["--mrr", "nan"], ["--aov", "0"], ["--mrr", "-5"]):
            proc = subprocess.run([sys.executable, str(ROOT / "mor_cost_cli.py"), *bad], capture_output=True, text=True)
            self.assertEqual(proc.returncode, 2, msg=f"Expected exit 2 for {bad}, got {proc.returncode}")


if __name__ == "__main__":
    unittest.main()
