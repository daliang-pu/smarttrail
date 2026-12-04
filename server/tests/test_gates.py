"""Unit tests for the six safety gates (server/gates.py).

Run from repo/server/:  ../.venv/bin/python -m unittest discover -s tests -v
Pure functions — no network, no credentials.
"""

import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from gates import all_pass, evaluate_gates, gate_bundled, gate_dev_holding, \
    gate_hourly_gain, gate_lp_locked, gate_top10, gate_wallet_holding

GOOD = {
    "dev_pct": 1.8, "top10_pct": 29.7, "max_shared_funder": 1,
    "lp_locked_pct": 98.0, "has_report": True,
    "gain_1h_pct": -1.1, "wallet_balance": 2_450_000,
    "wallet_post_buy_balance": 2_450_000,
}


class TestGate1DevHolding(unittest.TestCase):
    def test_under_5_passes(self):
        self.assertTrue(gate_dev_holding(4.99).passed)

    def test_at_5_fails(self):
        self.assertFalse(gate_dev_holding(5.0).passed)

    def test_unknown_fails_closed(self):
        self.assertFalse(gate_dev_holding(None).passed)


class TestGate2Top10(unittest.TestCase):
    def test_under_50_passes(self):
        self.assertTrue(gate_top10(49.9).passed)

    def test_at_50_fails(self):
        self.assertFalse(gate_top10(50.0).passed)


class TestGate3Bundled(unittest.TestCase):
    def test_two_sharing_passes(self):
        self.assertTrue(gate_bundled(2).passed)

    def test_three_sharing_fails(self):
        self.assertFalse(gate_bundled(3).passed)

    def test_unknown_fails_closed(self):
        self.assertFalse(gate_bundled(None).passed)


class TestGate4LpLocked(unittest.TestCase):
    def test_90_and_up_passes(self):
        self.assertTrue(gate_lp_locked(90.0, True).passed)

    def test_unlocked_pool_fails(self):
        self.assertFalse(gate_lp_locked(0.0, True).passed)

    def test_no_lp_yet_bonding_curve_passes(self):
        # User decision 2026-12-04: null LP = bonding curve = PASS.
        self.assertTrue(gate_lp_locked(None, True).passed)

    def test_no_report_fails(self):
        self.assertFalse(gate_lp_locked(None, False).passed)
        self.assertFalse(gate_lp_locked(98.0, False).passed)


class TestGate5HourlyGain(unittest.TestCase):
    def test_under_100_passes(self):
        self.assertTrue(gate_hourly_gain(99.9).passed)

    def test_at_100_fails(self):
        self.assertFalse(gate_hourly_gain(100.0).passed)

    def test_too_new_no_1h_price_passes(self):
        self.assertTrue(gate_hourly_gain(None).passed)


class TestGate6WalletHolding(unittest.TestCase):
    def test_still_holding_passes(self):
        self.assertTrue(gate_wallet_holding(1_000_000, 1_000_000).passed)

    def test_sold_down_fails(self):
        self.assertFalse(gate_wallet_holding(500_000, 1_000_000).passed)

    def test_within_tolerance_passes(self):
        # 0.1% tolerance: 999,500 of 1,000,000 still passes.
        self.assertTrue(gate_wallet_holding(999_500, 1_000_000).passed)

    def test_unknown_fails_closed(self):
        self.assertFalse(gate_wallet_holding(None, 1_000_000).passed)


class TestEvaluateGates(unittest.TestCase):
    def test_all_good_passes(self):
        results = evaluate_gates(GOOD)
        self.assertEqual(len(results), 6)
        self.assertTrue(all_pass(results))

    def test_one_failure_blocks(self):
        bad = dict(GOOD, dev_pct=22.6)
        results = evaluate_gates(bad)
        self.assertFalse(all_pass(results))
        self.assertFalse(results[0].passed)
        self.assertTrue(all(r.passed for r in results[1:]))

    def test_fixture_rug_token_fails_three_gates(self):
        # JELLYKIT fixture: dev 22.6%, top-10 61.3%, 1h +145% -> 3 fails.
        jelly = {"dev_pct": 22.6, "top10_pct": 61.3, "max_shared_funder": 1,
                 "lp_locked_pct": 0.0, "has_report": True,
                 "gain_1h_pct": 145.0, "wallet_balance": 1_100_000,
                 "wallet_post_buy_balance": 1_100_000}
        results = evaluate_gates(jelly)
        failed = [r.id for r in results if not r.passed]
        self.assertEqual(failed, [1, 2, 4, 5])

    def test_results_serialize(self):
        for r in evaluate_gates(GOOD):
            d = r.to_dict()
            self.assertEqual(set(d), {"id", "name", "passed", "value", "reason"})


if __name__ == "__main__":
    unittest.main()
