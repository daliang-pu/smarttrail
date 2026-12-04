"""SmartTrail — REPLAY fixtures.

A small, hand-built sample of smart-money buys + gate results used when
no live data source is configured. This is MOCK data: the wallets are
real tracked addresses (seed list), but the buys, prices and gate
measurements are illustrative samples so the demo works with zero
credentials. Live mode (Week 1–2) replaces this with Helius WS events
via server/adapters/ — the API shape stays identical.
"""

from __future__ import annotations

# Sample feed events, newest first. "score" is the 10-min window score
# from server/scoring.py; "gates" is the measured input dict for
# server/gates.py (see GATES.md for what each field means).
SAMPLE_EVENTS = [
    {
        "id": "evt-005",
        "mint": "Cupsey1111111111111111111111111111111111111111",
        "symbol": "CUPSEY",
        "name": "Cupsey",
        "side": "BUY",
        "sol_amount": 10.0,
        "wallets": ["DpgQAMZYPWa7kSwhAkay9ZqrPCoMVV8egNaLGGvvuhhJ",
                    "7xKXtg2CW87d97TXJSDpbD5jBkheTqA83TZRuJosgAsU"],
        "wallet_count": 2,
        "score": 80,
        "price_usd": 0.00421,
        "tx": "5CupseySampleTxSignature11111111111111111111111111111111",
        "timestamp": "2026-12-04T14:20:00Z",
        "gates_input": {
            "dev_pct": 1.8, "top10_pct": 29.7, "max_shared_funder": 1,
            "lp_locked_pct": 98.0, "has_report": True,
            "gain_1h_pct": -1.1, "wallet_balance": 2_450_000,
            "wallet_post_buy_balance": 2_450_000,
        },
    },
    {
        "id": "evt-004",
        "mint": "Stonk11111111111111111111111111111111111111111",
        "symbol": "STONK",
        "name": "Stonk",
        "side": "BUY",
        "sol_amount": 4.2,
        "wallets": ["9WzDXwBbmkg8ZTbNMqUxvQRAyrZzDsGYdLVZRde1r8"],
        "wallet_count": 1,
        "score": 55,
        "price_usd": 0.06798,
        "tx": "5StonkSampleTxSignature22222222222222222222222222222222",
        "timestamp": "2026-12-04T14:12:00Z",
        "gates_input": {
            "dev_pct": 0.4, "top10_pct": 41.2, "max_shared_funder": 2,
            "lp_locked_pct": None, "has_report": True,
            "gain_1h_pct": 12.4, "wallet_balance": 61_800,
            "wallet_post_buy_balance": 61_800,
        },
    },
    {
        "id": "evt-003",
        "mint": "Jelly11111111111111111111111111111111111111111",
        "symbol": "JELLYKIT",
        "name": "JellyKit",
        "side": "BUY",
        "sol_amount": 12.5,
        "wallets": ["DpgQAMZYPWa7kSwhAkay9ZqrPCoMVV8egNaLGGvvuhhJ",
                    "7xKXtg2CW87d97TXJSDpbD5jBkheTqA83TZRuJosgAsU",
                    "3J98t1WpEZ73CNmQviecrnyiWrnqRhWNLy6i9xL6oQJ9"],
        "wallet_count": 3,
        "score": 93,
        "price_usd": 0.00187,
        "tx": "5JellySampleTxSignature3333333333333333333333333333333",
        "timestamp": "2026-12-04T14:05:00Z",
        "gates_input": {
            "dev_pct": 22.6, "top10_pct": 61.3, "max_shared_funder": 1,
            "lp_locked_pct": 0.0, "has_report": True,
            "gain_1h_pct": 145.0, "wallet_balance": 1_100_000,
            "wallet_post_buy_balance": 1_100_000,
        },
    },
    {
        "id": "evt-002",
        "mint": "Termi11111111111111111111111111111111111111111",
        "symbol": "TERMINUS",
        "name": "Terminus",
        "side": "SELL",
        "sol_amount": 6.0,
        "wallets": ["7xKXtg2CW87d97TXJSDpbD5jBkheTqA83TZRuJosgAsU"],
        "wallet_count": 1,
        "score": 45,
        "price_usd": 0.09310,
        "tx": "5TermSampleTxSignature4444444444444444444444444444444",
        "timestamp": "2026-12-04T13:58:00Z",
        "gates_input": {
            "dev_pct": 2.1, "top10_pct": 33.0, "max_shared_funder": 1,
            "lp_locked_pct": 95.0, "has_report": True,
            "gain_1h_pct": 8.2, "wallet_balance": 0,
            "wallet_post_buy_balance": 540_000,
        },
    },
    {
        "id": "evt-001",
        "mint": "Solve11111111111111111111111111111111111111111",
        "symbol": "SOLVE",
        "name": "Solve",
        "side": "BUY",
        "sol_amount": 1.1,
        "wallets": ["3J98t1WpEZ73CNmQviecrnyiWrnqRhWNLy6i9xL6oQJ9"],
        "wallet_count": 1,
        "score": 50,
        "price_usd": 0.00230,
        "tx": "5SolveSampleTxSignature5555555555555555555555555555555",
        "timestamp": "2026-12-04T13:41:00Z",
        "gates_input": {
            "dev_pct": 3.9, "top10_pct": 47.8, "max_shared_funder": 4,
            "lp_locked_pct": 91.0, "has_report": True,
            "gain_1h_pct": 3.0, "wallet_balance": 480_000,
            "wallet_post_buy_balance": 480_000,
        },
    },
]

# Gate inputs keyed by mint for the token-detail endpoint.
GATES_BY_MINT = {e["mint"]: e["gates_input"] for e in SAMPLE_EVENTS}
TOKENS_BY_MINT = {
    e["mint"]: {
        "mint": e["mint"], "symbol": e["symbol"], "name": e["name"],
        "price_usd": e["price_usd"], "side": e["side"],
        "score": e["score"], "timestamp": e["timestamp"],
    }
    for e in SAMPLE_EVENTS
}
