#!/usr/bin/env python3
"""SmartTrail — signal scoring (fresh implementation, Dec 2026).

Wallet-count-driven score over a 10-minute window, capped 0–95,
>= 70 surfaces as a hot signal. Pure function — no I/O, no network.

  wallets buying same token in 10 min | base score
  -----------------------------------|-----------
  1                                  | 45
  2                                  | 65
  3                                  | 78
  4+                                 | 88

Plus a size bonus on total SOL bought in the window:
  < 0.5 SOL -> +0 | < 2 -> +5 | < 5 -> +10 | < 10 -> +15 | >= 10 -> +20

Plus a quality bonus: (avg_quality - 0.45) * 40, clamped to [-5, +10],
where quality = 0.6 * win_rate + 0.4 * min(profit_rate, 2.0) / 2.0
in [0, 1] (see scoring in the product plan, section 4.3).

Total is clamped to [0, 95]. A single-wallet buy normally scores
< 70 and is shown in the feed but not surfaced as hot; 2+ wallets
in 10 minutes normally reach >= 70.
"""

from __future__ import annotations

SURFACE_THRESHOLD = 70
SCORE_MIN = 0
SCORE_MAX = 95

_BASE_BY_WALLETS = {1: 45, 2: 65, 3: 78}


def wallet_quality(win_rate: float, profit_rate: float) -> float:
    """Quality of one wallet in [0, 1]."""
    capped_profit = min(max(profit_rate, 0.0), 2.0)
    return 0.6 * win_rate + 0.4 * capped_profit / 2.0


def _size_bonus(total_sol: float) -> int:
    if total_sol < 0.5:
        return 0
    if total_sol < 2:
        return 5
    if total_sol < 5:
        return 10
    if total_sol < 10:
        return 15
    return 20


def _quality_bonus(avg_quality: float) -> float:
    return max(-5.0, min(10.0, (avg_quality - 0.45) * 40))


def score_signal(wallet_count: int, total_sol: float,
                 avg_quality: float) -> dict:
    """Score one token's buys in a 10-min window.

    Returns {"score": int, "base": int, "size_bonus": int,
    "quality_bonus": float, "surfaced": bool}.
    """
    n = max(1, wallet_count)
    base = _BASE_BY_WALLETS.get(n, 88)
    size = _size_bonus(total_sol)
    quality = _quality_bonus(avg_quality)
    total = max(SCORE_MIN, min(SCORE_MAX, base + size + quality))
    return {
        "score": int(round(total)),
        "base": base,
        "size_bonus": size,
        "quality_bonus": round(quality, 1),
        "surfaced": int(round(total)) >= SURFACE_THRESHOLD,
    }
