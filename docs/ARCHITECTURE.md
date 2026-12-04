# Architecture — SmartTrail

Sprint: Colosseum Eternal Winter 2026–27 (Dec 4, 2026 – Jan 1, 2027).
Status: **Week 1 scaffold**. Live adapters are stubs; the app runs in
REPLAY mode until Week 1–2 wiring lands.

## Diagram

```
                         ┌──────────────────────────────┐
                         │  Browser (static SPA)        │
                         │  frontend/index.html + js/   │
                         │  • feed view (SSE + fallback)│
                         │  • leaderboard                 │
                         │  • token detail + 6 gates      │
                         │  • paper portfolio (localStorage)
                         └──────────────┬───────────────┘
                                        │ REST + SSE (public)
                                        ▼
                         ┌──────────────────────────────┐
                         │  FastAPI feed engine         │
                         │  server/app.py               │
                         │  • /api/feed, /api/signals   │
                         │  • /api/wallets, /api/tokens │
                         │  • /api/feed/stream (SSE)    │
                         └──────────────┬───────────────┘
                                        │
              ┌─────────────┬───────────┼──────────────┐
              ▼             ▼           ▼              ▼
        scoring.py     gates.py    fixtures.py    adapters/ (stubs)
        10-min window  6 gates     REPLAY data    Helius WS, ave.ai,
        score 0–95     pure fns    sample events  Jupiter, DexScreener,
        ≥70 surfaces   no I/O      + gate inputs  RugCheck — NOT wired
```

## Why this stack

- **Static frontend, no framework, no build step.** Same approach as the
  earlier SmartPerps terminal: it builds in seconds, deploys anywhere
  (GitHub Pages, free), and there is no toolchain to break during a demo.
- **Python + FastAPI backend, one small service.** The engine patterns
  (WS subscription, tx parsing, scoring, gates) are proven in Python;
  FastAPI serves read-only REST + SSE.
- **No server-side persistence.** Engine state is in-memory + JSON files;
  paper portfolios live in each visitor's browser `localStorage`. No
  database to pay for, provision, or back up. A restart loses only the
  10-min scoring window, which rebuilds from live events.

## Modes

| Mode | When | What the user sees |
|---|---|---|
| `live` | Helius WS connected (Week 1–2) | Real buys < 5 s after on-chain |
| `replay` | Backend up, no live source yet (today) | Bundled sample events, badge says REPLAY |
| `offline` | Backend unreachable | Banner "feed offline — replay mode" + bundled replay copy in the frontend JS |

The frontend always renders. The mode badge (top right) always shows
which mode is active.

## Data flow (live, Week 1–2)

1. Helius WS `logsSubscribe` per tracked wallet → signature.
2. `getTransaction` (jsonParsed, up to 4 retries) → parse
   `preTokenBalances`/`postTokenBalances` + SOL delta → BUY or SELL.
   Dust buys < 0.1 SOL ignored. Signatures deduped (last 5,000).
3. Scoring: 10-min window per token → score 0–95; ≥ 70 surfaces as a
   hot signal; 30-min re-surface cooldown.
4. Gates run **only on surfaced (≥ 70) tokens** — the biggest saver of
   Helius free-tier credits.
5. SSE pushes the event; the frontend renders it, and the paper
   portfolio can copy it with one click.

## Rate-limit discipline

Retry once with a 1 s sleep, then record the failure and move on. A slow
API never blocks the feed. Every gate records `pass: false` with a reason
when its data source fails — failures are visible, never silent passes.

## Secrets

Helius / ave.ai keys live in **server environment variables only**.
Never in the repo, never in the frontend. The frontend never talks to
Helius directly; it talks to this backend, which proxies.

## Hosting ($0)

- Frontend: GitHub Pages (free, no card).
- Backend: Render free tier (primary — verify no card required in Week 1);
  fallback Fly.io free allowance or Oracle Cloud free tier.
- A free uptime ping (e.g. 5-min cron on `/api/health`) keeps the free
  backend warm — to be verified as allowed on the chosen host.
