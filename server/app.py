#!/usr/bin/env python3
"""SmartTrail — feed engine (FastAPI).

PAPER / SIMULATED trading only. No wallet, no keypair, no signing,
no real transactions anywhere in this service.

Modes:
  REPLAY (default, zero credentials): serves the bundled fixture
    events in server/fixtures.py. This is what the public demo uses
    until live adapters are wired (see server/adapters/).
  LIVE (Week 1–2): Helius WS events replace the fixture feed.
    Enabled only when HELIUS_API_KEY is set AND the watcher is
    implemented; until then the app stays in REPLAY and says so.

Run:
  cd server && ../.venv/bin/uvicorn app:app --reload --port 8000
  (or from repo root: .venv/bin/uvicorn server.app:app --port 8000
   — app.py inserts its own directory on sys.path either way.)

Endpoints:
  GET  /                        service info
  GET  /api/health              status + mode + wallet count
  GET  /api/feed?limit=N        recent smart-money buys/sells
  GET  /api/feed/stream         SSE stream (replay events + heartbeat)
  GET  /api/signals             hot signals only (score >= 70, with gates)
  GET  /api/wallets             leaderboard, ranked by profit rate
  GET  /api/wallets/{address}   one wallet + its recent events
  GET  /api/tokens/{mint}       token detail
  GET  /api/tokens/{mint}/gates token gate results (PASS/FAIL + reasons)
"""

from __future__ import annotations

import asyncio
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import StreamingResponse

from fixtures import GATES_BY_MINT, SAMPLE_EVENTS, TOKENS_BY_MINT
from gates import all_pass, evaluate_gates
from scoring import SURFACE_THRESHOLD, wallet_quality

APP_VERSION = "0.1.0-scaffold"
MODE = "replay"  # "live" only once the Helius watcher lands (Week 1)

app = FastAPI(title="SmartTrail feed engine", version=APP_VERSION)

# Demo frontend is a static site on another origin/port; allow it.
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["GET"],
    allow_headers=["*"],
)

_WALLETS_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                             "data", "wallets.json")


def _load_wallets() -> list[dict]:
    with open(_WALLETS_PATH) as f:
        wallets = json.load(f)
    for w in wallets:
        w["quality"] = round(
            wallet_quality(w["win_rate"], w["profit_rate"]), 3)
        w["short"] = f"{w['address'][:4]}…{w['address'][-4:]}"
    return wallets


WALLETS = _load_wallets()
WALLET_INDEX = {w["address"]: w for w in WALLETS}


def _event_view(event: dict) -> dict:
    """Public shape of a feed event."""
    return {
        "id": event["id"],
        "mint": event["mint"],
        "symbol": event["symbol"],
        "name": event["name"],
        "side": event["side"],
        "sol_amount": event["sol_amount"],
        "wallets": event["wallets"],
        "wallet_count": event["wallet_count"],
        "score": event["score"],
        "surfaced": event["score"] >= SURFACE_THRESHOLD,
        "price_usd": event["price_usd"],
        "tx": event["tx"],
        "timestamp": event["timestamp"],
    }


def _gate_view(mint: str) -> dict:
    inputs = GATES_BY_MINT[mint]
    results = evaluate_gates(inputs)
    return {
        "mint": mint,
        "gates": [r.to_dict() for r in results],
        "all_pass": all_pass(results),
    }


@app.get("/")
def root() -> dict:
    return {
        "name": "SmartTrail feed engine",
        "version": APP_VERSION,
        "mode": MODE,
        "paper_only": True,
        "docs": "/docs",
        "health": "/api/health",
    }


@app.get("/api/health")
def health() -> dict:
    return {
        "status": "ok",
        "mode": MODE,
        "version": APP_VERSION,
        "wallets_tracked": len(WALLETS),
        "events_available": len(SAMPLE_EVENTS),
        "paper_only": True,
    }


@app.get("/api/feed")
def feed(limit: int = 50) -> dict:
    return {
        "mode": MODE,
        "events": [_event_view(e) for e in SAMPLE_EVENTS[: max(1, limit)]],
    }


@app.get("/api/signals")
def signals() -> dict:
    hot = [e for e in SAMPLE_EVENTS if e["score"] >= SURFACE_THRESHOLD]
    out = []
    for e in hot:
        view = _event_view(e)
        view["gates"] = _gate_view(e["mint"])
        out.append(view)
    return {"mode": MODE, "signals": out}


@app.get("/api/wallets")
def wallets() -> dict:
    ranked = sorted(WALLETS, key=lambda w: -w["profit_rate"])
    return {"mode": MODE, "count": len(ranked), "wallets": ranked}


@app.get("/api/wallets/{address}")
def wallet_detail(address: str) -> dict:
    w = WALLET_INDEX.get(address)
    if w is None:
        raise HTTPException(status_code=404, detail="Wallet not tracked.")
    events = [_event_view(e) for e in SAMPLE_EVENTS
              if address in e["wallets"]]
    return {"wallet": w, "recent_events": events,
            "events_count": len(events)}


@app.get("/api/tokens/{mint}")
def token_detail(mint: str) -> dict:
    token = TOKENS_BY_MINT.get(mint)
    if token is None:
        raise HTTPException(status_code=404, detail="Token not in feed.")
    return {"mode": MODE, "token": token, "gates": _gate_view(mint)}


@app.get("/api/tokens/{mint}/gates")
def token_gates(mint: str) -> dict:
    if mint not in GATES_BY_MINT:
        raise HTTPException(status_code=404, detail="Token not in feed.")
    return {"mode": MODE, **_gate_view(mint)}


@app.get("/api/feed/stream")
async def feed_stream():
    """SSE: replay the fixture events, then heartbeat every 15 s.

    Live mode (Week 1) will push real Helius WS events here instead.
    The frontend treats a dropped connection as 'feed offline' and
    falls back to its bundled replay copy.
    """

    async def gen():
        yield f"event: mode\ndata: {json.dumps({'mode': MODE})}\n\n"
        for e in SAMPLE_EVENTS:
            yield (f"event: buy\ndata: "
                   f"{json.dumps(_event_view(e))}\n\n")
            await asyncio.sleep(0.5)
        while True:
            yield ": heartbeat\n\n"
            await asyncio.sleep(15)

    return StreamingResponse(gen(), media_type="text/event-stream",
                             headers={"Cache-Control": "no-cache"})
