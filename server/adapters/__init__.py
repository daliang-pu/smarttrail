"""SmartTrail — live data adapters (STUBS for Week 1).

These modules are the ONLY place that talks to outside data sources.
They are deliberately NOT wired to any secret: every adapter reads its
credentials from environment variables at call time and raises
AdapterNotConfigured when the key is absent. The FastAPI app runs in
REPLAY mode (fixtures) until adapters are implemented and keys are set.

Planned wiring (see docs/ARCHITECTURE.md):
  helius.py     — Helius WebSocket logsSubscribe per wallet + RPC
                  getTransaction / getTokenLargestAccounts / getTokenSupply
                  (needs HELIUS_API_KEY)
  ave.py        — ave.ai wallet stats + smart-money feed polling
                  (needs AVE_API_KEY; free tier 1 req/s)
  jupiter.py    — Jupiter Price API v3 lite, keyless
  dexscreener.py— DexScreener free API, keyless (browser User-Agent)
  rugcheck.py   — RugCheck free API, keyless

Rule: no adapter is ever called from the request path until its
implementation lands AND its key is present. A slow API must never
block the feed — retry once with a 1 s sleep, then record the failure.
"""

from __future__ import annotations

import os


class AdapterNotConfigured(RuntimeError):
    """Raised when a live adapter is called without its credentials."""


def require_env(name: str) -> str:
    """Read a secret from the environment. Never from the repo, never
    from the frontend. Raises AdapterNotConfigured when absent."""
    value = os.environ.get(name)
    if not value:
        raise AdapterNotConfigured(
            f"{name} is not set — live mode unavailable, staying in REPLAY mode. "
            f"See README.md ('Plugging in live data') for how to set it."
        )
    return value


# --- Stubs: implemented in Week 1–2 ---------------------------------------
# Each function below is the intended interface. Bodies raise
# NotImplementedError until their week lands; the app never calls them
# in REPLAY mode.

def helius_watch_wallets(wallets: list[str]):  # pragma: no cover
    """Week 1: subscribe Helius WS logsSubscribe per wallet, yield events."""
    require_env("HELIUS_API_KEY")
    raise NotImplementedError("Helius WS watcher lands in Week 1 (Dec 5–6).")


def ave_wallet_stats(wallet: str):  # pragma: no cover
    """Week 2: fetch one wallet's ave.ai stats (profit, win rate, trades)."""
    require_env("AVE_API_KEY")
    raise NotImplementedError("ave.ai adapter lands in Week 2 (Dec 14–15).")


def jupiter_price(mints: list[str]):  # pragma: no cover
    """Week 2: batch USD prices from Jupiter Price API v3 lite (keyless)."""
    raise NotImplementedError("Jupiter price adapter lands in Week 2.")


def dexscreener_token(mint: str):  # pragma: no cover
    """Week 2: pair data (price, h1 change, volume, liquidity) — keyless."""
    raise NotImplementedError("DexScreener adapter lands in Week 2.")


def rugcheck_report(mint: str):  # pragma: no cover
    """Week 2: RugCheck report (lpLockedPct, creator, holders) — keyless."""
    raise NotImplementedError("RugCheck adapter lands in Week 2.")
