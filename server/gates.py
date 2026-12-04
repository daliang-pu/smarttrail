#!/usr/bin/env python3
"""SmartTrail — the six safety gates (fresh implementation, Dec 2026).

PAPER / SIMULATED trading only. No wallet, no keypair, no signing,
no real transactions anywhere in this file.

Gate thresholds (user-confirmed 2026-12-04, carried over from the
private copy-trader as *definitions* — every line of code here is new):

  1. Dev holding:      dev/creator wallet holds < 5% of supply.
  2. Top-10 hold:      top 10 holders combined < 50%, excluding
                       pool + burn accounts.
  3. No bundled buys:  < 3 of the top 10 share one known SOL funder.
                       Fails only on 3+ sharing one KNOWN funder;
                       an unknown funder counts as unknown, not sharing.
  4. LP locked:        LP locked >= 90% (RugCheck lpLockedPct).
                       null = no LP yet = PASS (bonding-curve token,
                       pre-graduation — user decision 2026-12-04).
                       An existing but unlocked pool reports 0 and
                       still FAILS. No RugCheck report at all = FAIL.
  5. Not already pumped: last-1h gain < 100%. No 1h-ago price
                       (token too new) is treated as 0% (pass).
  6. Smart wallet still holding: triggering wallet's balance >= its
                       post-buy balance (within 0.1% tolerance).

Design: every gate is a pure function of measured inputs. Data
fetching lives in server/adapters/; this module never touches the
network, so it is unit-testable with zero credentials.
"""

from __future__ import annotations

from dataclasses import dataclass

# --- Thresholds (single source of truth) ---------------------------------

DEV_MAX_PCT = 5.0          # gate 1: dev holding must be < 5%
TOP10_MAX_PCT = 50.0       # gate 2: top-10 combined must be < 50%
BUNDLE_MAX_SHARED = 3      # gate 3: fails on 3+ sharing one known funder
LP_LOCK_MIN_PCT = 90.0     # gate 4: LP locked must be >= 90%
HOUR_GAIN_MAX_PCT = 100.0  # gate 5: 1h gain must be < 100%
HOLDING_TOLERANCE = 0.001  # gate 6: 0.1% tolerance on post-buy balance


@dataclass
class GateResult:
    """One gate's verdict, shown verbatim in the UI reason box."""

    id: int
    name: str
    passed: bool
    value: str        # measured value, human-readable (e.g. "2.3%")
    reason: str       # one-line explanation of the verdict

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "name": self.name,
            "passed": self.passed,
            "value": self.value,
            "reason": self.reason,
        }


def gate_dev_holding(dev_pct: float | None) -> GateResult:
    """Gate 1 — dev/creator holding < 5% of supply."""
    if dev_pct is None:
        return GateResult(1, "Dev holding", False, "unknown",
                          "Dev holding could not be measured — fail closed.")
    ok = dev_pct < DEV_MAX_PCT
    return GateResult(
        1, "Dev holding", ok, f"{dev_pct:.2f}%",
        f"Dev holds {dev_pct:.2f}% of supply "
        f"({'under' if ok else 'over'} the {DEV_MAX_PCT:.0f}% limit).",
    )


def gate_top10(top10_pct: float | None) -> GateResult:
    """Gate 2 — top-10 holders combined < 50% (excl. pool/burn)."""
    if top10_pct is None:
        return GateResult(1 + 1, "Top-10 concentration", False, "unknown",
                          "Top-10 concentration could not be measured — fail closed.")
    ok = top10_pct < TOP10_MAX_PCT
    return GateResult(
        2, "Top-10 concentration", ok, f"{top10_pct:.2f}%",
        f"Top 10 holders hold {top10_pct:.2f}% combined "
        f"({'under' if ok else 'over'} the {TOP10_MAX_PCT:.0f}% limit).",
    )


def gate_bundled(max_shared_funder: int | None) -> GateResult:
    """Gate 3 — no bundled buys: < 3 of top 10 share one known funder."""
    if max_shared_funder is None:
        return GateResult(3, "No bundled buys", False, "unknown",
                          "Funder data unavailable — fail closed.")
    ok = max_shared_funder < BUNDLE_MAX_SHARED
    return GateResult(
        3, "No bundled buys", ok, f"{max_shared_funder} shared",
        f"Largest group sharing one known funder: {max_shared_funder} holder(s) "
        f"({'under' if ok else 'at/over'} the fail threshold of {BUNDLE_MAX_SHARED}).",
    )


def gate_lp_locked(lp_locked_pct: float | None, has_report: bool) -> GateResult:
    """Gate 4 — LP locked >= 90%.

    lp_locked_pct is None when there is no LP yet (bonding-curve token):
    that PASSES. A pool that exists but is unlocked reports 0 and FAILS.
    No RugCheck report at all (has_report=False) FAILS.
    """
    if not has_report:
        return GateResult(4, "LP locked", False, "no report",
                          "No RugCheck report — fail closed.")
    if lp_locked_pct is None:
        return GateResult(4, "LP locked", True, "no LP yet",
                          "No LP yet (bonding-curve token) — passes per 2026-12-04 rule.")
    ok = lp_locked_pct >= LP_LOCK_MIN_PCT
    return GateResult(
        4, "LP locked", ok, f"{lp_locked_pct:.1f}%",
        f"LP locked {lp_locked_pct:.1f}% "
        f"({'at/above' if ok else 'below'} the {LP_LOCK_MIN_PCT:.0f}% minimum).",
    )


def gate_hourly_gain(gain_pct: float | None) -> GateResult:
    """Gate 5 — last-1h gain < 100%.

    gain_pct None = no price 1h ago (token too new) -> treated as 0% (pass).
    """
    if gain_pct is None:
        return GateResult(5, "Not already pumped", True, "too new",
                          "No price 1h ago (token too new) — treated as 0% gain, passes.")
    ok = gain_pct < HOUR_GAIN_MAX_PCT
    return GateResult(
        5, "Not already pumped", ok, f"{gain_pct:+.1f}%",
        f"1h gain {gain_pct:+.1f}% "
        f"({'under' if ok else 'at/over'} the {HOUR_GAIN_MAX_PCT:.0f}% limit).",
    )


def gate_wallet_holding(current_balance: float | None,
                        post_buy_balance: float | None) -> GateResult:
    """Gate 6 — triggering smart wallet still holding.

    Passes when current balance >= post-buy balance within 0.1% tolerance.
    """
    if current_balance is None or post_buy_balance is None:
        return GateResult(6, "Smart wallet holding", False, "unknown",
                          "Wallet balance could not be measured — fail closed.")
    ok = current_balance >= post_buy_balance * (1 - HOLDING_TOLERANCE)
    return GateResult(
        6, "Smart wallet holding", ok,
        f"{current_balance:,.0f} / {post_buy_balance:,.0f} tokens",
        f"Triggering wallet holds {current_balance:,.0f} tokens vs "
        f"{post_buy_balance:,.0f} at buy time "
        f"({'still holding' if ok else 'has sold down'}).",
    )


def evaluate_gates(inputs: dict) -> list[GateResult]:
    """Run all six gates over a dict of measured inputs.

    Expected keys: dev_pct, top10_pct, max_shared_funder,
    lp_locked_pct, has_report, gain_1h_pct, wallet_balance,
    wallet_post_buy_balance. Missing keys are treated as unknown
    (fail closed, except the documented null rules in gates 4/5).
    """
    return [
        gate_dev_holding(inputs.get("dev_pct")),
        gate_top10(inputs.get("top10_pct")),
        gate_bundled(inputs.get("max_shared_funder")),
        gate_lp_locked(inputs.get("lp_locked_pct"), inputs.get("has_report", False)),
        gate_hourly_gain(inputs.get("gain_1h_pct")),
        gate_wallet_holding(inputs.get("wallet_balance"),
                            inputs.get("wallet_post_buy_balance")),
    ]


def all_pass(results: list[GateResult]) -> bool:
    """True only when every gate passed."""
    return all(r.passed for r in results)
