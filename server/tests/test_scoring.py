"""Unit tests for signal scoring (server/scoring.py).

Run from repo/server/:  ../.venv/bin/python -m unittest discover -s tests -v
Pure function — no network, no credentials.
"""

import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from scoring import SURFACE_THRESHOLD, score_signal, wallet_quality


class TestScoreSignal(unittest.TestCase):
    def test_one_wallet_small_buy_not_surfaced(self):
        # 1 wallet, 0.4 SOL, avg quality 0.5 -> 45 + 0 + 2 = 47.
        r = score_signal(1, 0.4, 0.5)
        self.assertEqual(r["base"], 45)
        self.assertEqual(r["size_bonus"], 0)
        self.assertEqual(r["score"], 47)
        self.assertFalse(r["surfaced"])

    def test_two_wallets_normally_surface(self):
        # 2 wallets, 3 SOL, avg quality 0.5 -> 65 + 10 + 2 = 77.
        r = score_signal(2, 3.0, 0.5)
        self.assertEqual(r["score"], 77)
        self.assertTrue(r["surfaced"])

    def test_three_wallets_surface(self):
        r = score_signal(3, 1.0, 0.5)
        self.assertEqual(r["base"], 78)
        self.assertTrue(r["surfaced"])

    def test_four_plus_wallets_base_88(self):
        r = score_signal(6, 0.4, 0.45)
        self.assertEqual(r["base"], 88)
        self.assertEqual(r["score"], 88)

    def test_size_bonus_tiers(self):
        self.assertEqual(score_signal(1, 0.49, 0.45)["size_bonus"], 0)
        self.assertEqual(score_signal(1, 0.5, 0.45)["size_bonus"], 5)
        self.assertEqual(score_signal(1, 2.0, 0.45)["size_bonus"], 10)
        self.assertEqual(score_signal(1, 5.0, 0.45)["size_bonus"], 15)
        self.assertEqual(score_signal(1, 10.0, 0.45)["size_bonus"], 20)

    def test_quality_bonus_clamped(self):
        # avg quality 0.45 -> bonus 0; very high quality caps at +10.
        self.assertEqual(score_signal(1, 0.4, 0.45)["quality_bonus"], 0)
        self.assertEqual(score_signal(1, 0.4, 1.0)["quality_bonus"], 10)
        # very low quality floors at -5.
        self.assertEqual(score_signal(1, 0.4, 0.0)["quality_bonus"], -5)

    def test_score_capped_at_95(self):
        r = score_signal(10, 50.0, 1.0)
        self.assertEqual(r["score"], 95)

    def test_score_never_negative(self):
        r = score_signal(1, 0.1, 0.0)
        self.assertGreaterEqual(r["score"], 0)

    def test_surface_threshold_is_70(self):
        self.assertEqual(SURFACE_THRESHOLD, 70)
        # 2 wallets, 0.4 SOL, quality 0.45 -> 65 + 0 + 0 = 65, NOT surfaced:
        # size matters even with 2 wallets.
        self.assertFalse(score_signal(2, 0.4, 0.45)["surfaced"])


class TestWalletQuality(unittest.TestCase):
    def test_quality_formula(self):
        # 0.6*0.5 + 0.4*min(1.0,2)/2 = 0.3 + 0.2 = 0.5
        self.assertAlmostEqual(wallet_quality(0.5, 1.0), 0.5)

    def test_profit_rate_capped_at_2(self):
        self.assertAlmostEqual(wallet_quality(0.5, 5.0),
                               wallet_quality(0.5, 2.0))


if __name__ == "__main__":
    unittest.main()
