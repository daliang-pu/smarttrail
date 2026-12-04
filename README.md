# SmartTrail

> **Working title** — the product name is not yet final (see PLAN.md §1).
> "Follow the trail smart money leaves on-chain."

**SmartTrail is a public, real-time smart-money copy-trading terminal for Solana.**
Anyone can watch a curated list of proven profitable wallets, see their buys
the second they hit the chain, see each token pass or fail six transparent
safety gates before it is worth copying, and paper-trade along with a
simulated 10 SOL portfolio — no wallet, no money, no risk.

Built for the **Colosseum Eternal Winter 2026–27** sprint (Dec 4, 2026 –
Jan 1, 2027). Full product plan: [`../PLAN.md`](../PLAN.md) (repo parent dir;
in the GitHub repo this will live at `docs/` — see "Repo layout" below).

## What this is / is not

- **Paper / simulated trading only.** No real funds, no wallet keys, no
  signing, no real transactions anywhere in this repo.
- **No financial advice.** Passing the six gates is not a recommendation.
  Every number on the site is either live data or labelled paper/simulated.
- **$0 budget.** Only free tiers, no paid services, no payment methods.

## What works today (Week 1 scaffold)

- FastAPI feed engine serving the feed, hot signals, wallet leaderboard
  and per-token gate results — in **REPLAY mode** with bundled sample data,
  so the demo works with **zero credentials**.
- Static single-page frontend (vanilla HTML/CSS/JS, no build step): live
  feed view, wallet leaderboard, token detail with all 6 gates shown
  PASS/FAIL + reason, paper portfolio panel (10 SOL start, 1 SOL per
  paper copy, `localStorage` only).
- **Offline guarantee:** if the backend is unreachable the frontend shows
  a clear "feed offline — replay mode" banner and renders a bundled replay
  copy. A judge never sees a dead page.
- The six gates + the wallet-count scoring formula, implemented fresh as
  pure functions with 34 unit tests.

## How to run locally

Prerequisites: Python 3.11+.

```bash
# 1. Backend (from the repo root)
python3 -m venv .venv
.venv/bin/pip install -r server/requirements.txt
cd server && ../.venv/bin/uvicorn app:app --reload --port 8000

# 2. Frontend (new terminal, from the repo root)
cd frontend && python3 -m http.server 8080

# 3. Open http://localhost:8080
```

No API keys are needed — the backend starts in REPLAY mode and serves
sample data. Check health: `curl http://localhost:8000/api/health`.

### Run the tests

```bash
cd server && ../.venv/bin/python -m unittest discover -s tests -v
```

## API

| Endpoint | What it returns |
|---|---|
| `GET /api/health` | status, mode (`replay`/`live`), wallets tracked |
| `GET /api/feed?limit=N` | recent smart-money buys/sells, newest first |
| `GET /api/feed/stream` | SSE stream of feed events (+ heartbeat) |
| `GET /api/signals` | hot signals only (score ≥ 70), with gate results |
| `GET /api/wallets` | leaderboard, ranked by profit rate |
| `GET /api/wallets/{address}` | one wallet + its recent events |
| `GET /api/tokens/{mint}` | token detail |
| `GET /api/tokens/{mint}/gates` | the 6 gate results (PASS/FAIL + value + reason) |

## Architecture

```
browser (static SPA, GitHub Pages)
   │  REST + SSE
   ▼
FastAPI feed engine (server/app.py) ── REPLAY: bundled fixtures
   │                                    LIVE (Week 1–2): Helius WS
   ├─ server/gates.py    six safety gates (pure functions)
   ├─ server/scoring.py  10-min window score (pure function)
   ├─ server/fixtures.py sample events + gate inputs (mock data)
   ├─ server/adapters/   live sources, NOT wired (stubs)
   └─ server/data/wallets.json  25 tracked wallets (ave.ai seed stats)
```

Details: [`docs/ARCHITECTURE.md`](docs/ARCHITECTURE.md).
Gate + scoring rules with worked examples: [`docs/GATES.md`](docs/GATES.md).

## The six safety gates

| # | Gate | Rule |
|---|---|---|
| 1 | Dev holding | Dev/creator wallet holds **< 5%** of supply |
| 2 | Top-10 concentration | Top 10 holders combined **< 50%**, excl. pool/burn |
| 3 | No bundled buys | **< 3** of top 10 share one known SOL funder |
| 4 | LP locked | LP locked **≥ 90%**; `null` (no LP yet, bonding curve) = **PASS**; no report = FAIL |
| 5 | Not already pumped | Last-1h gain **< 100%**; no 1h-ago price = 0% (pass) |
| 6 | Smart wallet still holding | Triggering wallet balance ≥ its post-buy balance (±0.1%) |

**Scoring** (10-min window, capped 0–95, **≥ 70 surfaces**): 1 wallet 45 /
2 wallets 65 / 3 wallets 78 / 4+ wallets 88, + size bonus (0–20 by total
SOL) + quality bonus (−5…+10). See `docs/GATES.md`.

**Paper ledger:** 1 SOL per paper trade, 10 SOL hard cap, +5 SOL
cumulative target → sell all and stop, 10% trailing stop after a volume
surge, exit when a tracked wallet sells. Per-visitor, in-browser only.

## What is mock vs live

| Piece | Today | Later (Week 1–2) |
|---|---|---|
| Feed events | Bundled fixtures (`server/fixtures.py`) | Helius WebSocket, real buys |
| Wallet stats | Seed snapshot from ave.ai (`server/data/wallets.json`) | Weekly ave.ai refresh |
| Gate measurements | Sample inputs in fixtures | Live: Helius RPC + RugCheck + DexScreener |
| Prices | Sample prices in fixtures | Jupiter Price API v3 lite (keyless) |
| Portfolio | Real logic, browser `localStorage` | Same (client-side by design) |

## Plugging in live data (later weeks)

Live sources live behind `server/adapters/` and are **not wired to any
secret**. When an adapter is implemented, set its key as an environment
variable on the server only — never in the repo, never in the frontend:

```bash
export HELIUS_API_KEY="..."   # Helius WS + RPC
export AVE_API_KEY="..."      # ave.ai wallet stats (free tier, 1 req/s)
# Jupiter, DexScreener, RugCheck, GeckoTerminal are keyless.
```

Until `HELIUS_API_KEY` is set and the watcher lands, the app stays in
REPLAY mode and says so. See `server/adapters/__init__.py` for the
per-source status.

## $0-cost notes

- Frontend: static files — GitHub Pages (free, no card).
- Backend: Render free tier (primary; verify no card needed in Week 1),
  fallback Fly.io free allowance / Oracle Cloud free tier.
- Data: Helius free tier, ave.ai free tier (1 req/s), Jupiter lite,
  DexScreener, RugCheck, GeckoTerminal — all keyless or free.
- No database: engine state in-memory + JSON files; portfolios in the
  visitor's browser.

## Repo layout

```
smarttrail/
├── README.md
├── LICENSE                     MIT
├── frontend/                   static SPA (index.html, css/, js/)
├── server/
│   ├── app.py                  FastAPI: REST + SSE feed
│   ├── gates.py                the 6 safety gates (pure functions)
│   ├── scoring.py              10-min window score (pure function)
│   ├── fixtures.py             REPLAY sample events + gate inputs
│   ├── adapters/               live sources — stubs, not wired
│   ├── data/wallets.json       25 tracked wallets (seed stats)
│   ├── tests/                  unit tests (34, stdlib unittest)
│   └── requirements.txt        fastapi + uvicorn, pinned
├── docs/
│   ├── ARCHITECTURE.md
│   └── GATES.md
└── .github/workflows/          CI: unit tests on every push
```

Note: the product plan (`PLAN.md`) uses `backend/` in its layout sketch;
this scaffold uses `server/` (the name in the build task). Same contents.

## License

MIT — see [LICENSE](LICENSE).
