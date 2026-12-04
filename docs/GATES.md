# The six gates + scoring — SmartTrail

Implemented fresh in `server/gates.py` and `server/scoring.py` as pure
functions (no network, no credentials). Thresholds are user-confirmed
2026-12-04 and unchanged from the private copy-trader.

## The six gates

A token is paper-copyable only when **all six pass**. A token that fails
any gate is shown as SKIPPED with the failing gate(s) highlighted — never
hidden. Every gate shows its measured value and a one-line reason.

| # | Gate | Rule | Fail-closed? |
|---|---|---|---|
| 1 | Dev holding | Dev/creator wallet holds **< 5%** of supply | Unknown → FAIL |
| 2 | Top-10 concentration | Top 10 holders combined **< 50%**, excl. pool + burn | Unknown → FAIL |
| 3 | No bundled buys | **< 3** of the top 10 share one known SOL funder | Unknown → FAIL |
| 4 | LP locked | LP locked **≥ 90%** | No report → FAIL; `null` (no LP yet, bonding curve) → **PASS** |
| 5 | Not already pumped | Last-1h gain **< 100%** | No 1h-ago price (too new) → 0% → PASS |
| 6 | Smart wallet still holding | Triggering wallet balance ≥ post-buy balance (±0.1%) | Unknown → FAIL |

### Judgement calls (documented, not hidden)

- **Gate 4, bonding curve:** a pump.fun token pre-graduation has no LP
  yet, so RugCheck returns `lpLockedPct: null`. Per the user decision of
  2026-12-04 this **passes**. An existing but unlocked pool reports `0`
  and still **fails**. No RugCheck report at all **fails**.
- **Gate 3, unknown funders:** a holder whose funder cannot be
  determined counts as "unknown", not as sharing. The gate fails only
  when **3+ holders share one KNOWN funder**.
- **Gate 2, pool exclusion:** pool accounts are identified by known AMM
  program owners AND DexScreener pair addresses (pumpswap/Raydium vaults
  are owned by the pair PDA, not the AMM program).
- **Gate 5, too-new tokens:** no price 1h ago means no evidence of a
  pump, so it passes and is logged as such.

## Scoring (10-min window)

Wallet-count-driven, capped **0–95**, **≥ 70 surfaces** as a hot signal.

| Wallets buying same token in 10 min | Base score |
|---|---|
| 1 | 45 |
| 2 | 65 |
| 3 | 78 |
| 4+ | 88 |

Plus **size bonus** on total SOL in the window: < 0.5 → +0; < 2 → +5;
< 5 → +10; < 10 → +15; ≥ 10 → +20.

Plus **quality bonus**: `(avg_quality − 0.45) × 40`, clamped to
[−5, +10], where `quality = 0.6 × win_rate + 0.4 × min(profit_rate, 2.0) / 2.0`
in [0, 1].

A single-wallet buy normally scores < 70 and is shown in the feed but
not surfaced; 2+ wallets in 10 minutes normally reach ≥ 70. A token is
not re-surfaced within a 30-min cooldown.

## Worked examples (from the unit tests)

- **1 wallet, 0.4 SOL, quality 0.50** → 45 + 0 + 2 = **47**, not surfaced.
- **2 wallets, 3 SOL, quality 0.50** → 65 + 10 + 2 = **77**, surfaced.
- **3 wallets, 1 SOL, quality 0.50** → 78 + 5 + 2 = **85**, surfaced.
- **10 wallets, 50 SOL, quality 1.0** → 88 + 20 + 10 = 118 → capped at **95**.

## Worked gate example (fixture token JELLYKIT)

Measured: dev 22.6%, top-10 61.3%, 1 shared funder, LP locked 0%,
1h gain +145%, wallet still holding. Result: gates 1, 2, 4, 5 FAIL →
token SKIPPED, shown with the four failing gates highlighted.

## Paper ledger rules

1 SOL per paper trade, 10 SOL hard cap deployed, cumulative paper P&L
≥ +5 SOL → sell all and STOP. Trailing stop 10% from the high since
entry, activated only after a volume surge (5-min volume ≥ 2× the
prior-hour 5-min average). Exit when any tracked wallet sells any amount
of a held token. Every decision logged with its reason.
