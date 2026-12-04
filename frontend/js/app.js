/* SmartTrail frontend — vanilla JS, no build step.
 *
 * Data comes from the backend API (API_BASE). If the backend is
 * unreachable the page NEVER goes dead: it shows a clear
 * "feed offline — replay mode" banner and renders the bundled replay
 * copy (BUNDLED_REPLAY) so a judge always sees a working product.
 *
 * Paper portfolio: per-visitor, localStorage only. 10 SOL start,
 * 1 SOL per paper copy, 10 SOL hard cap. No backend, no account,
 * no real money.
 */
"use strict";

const API_BASE =
  (window.SMARTRAIL_API_BASE || "").replace(/\/$/, "") ||
  (location.hostname === "localhost" || location.hostname === "127.0.0.1"
    ? "http://localhost:8000"
    : "http://localhost:8000"); // demo default; set window.SMARTRAIL_API_BASE to override

/* Bundled replay copy — used ONLY when the backend is unreachable.
 * Same shape as GET /api/feed. A small sample so the page always works. */
const BUNDLED_REPLAY = [
  { id: "evt-005", mint: "Cupsey1111111111111111111111111111111111111111",
    symbol: "CUPSEY", name: "Cupsey", side: "BUY", sol_amount: 10.0,
    wallets: ["DpgQAMZYPWa7kSwhAkay9ZqrPCoMVV8egNaLGGvvuhhJ",
              "7xKXtg2CW87d97TXJSDpbD5jBkheTqA83TZRuJosgAsU"],
    wallet_count: 2, score: 80, surfaced: true, price_usd: 0.00421,
    tx: "5CupseySampleTxSignature11111111111111111111111111111111",
    timestamp: "2026-12-04T14:20:00Z" },
  { id: "evt-004", mint: "Stonk11111111111111111111111111111111111111111",
    symbol: "STONK", name: "Stonk", side: "BUY", sol_amount: 4.2,
    wallets: ["9WzDXwBbmkg8ZTbNMqUxvQRAyrZzDsGYdLVZRde1r8"],
    wallet_count: 1, score: 55, surfaced: false, price_usd: 0.06798,
    tx: "5StonkSampleTxSignature22222222222222222222222222222222",
    timestamp: "2026-12-04T14:12:00Z" },
  { id: "evt-003", mint: "Jelly11111111111111111111111111111111111111111",
    symbol: "JELLYKIT", name: "JellyKit", side: "BUY", sol_amount: 12.5,
    wallets: ["DpgQAMZYPWa7kSwhAkay9ZqrPCoMVV8egNaLGGvvuhhJ",
              "7xKXtg2CW87d97TXJSDpbD5jBkheTqA83TZRuJosgAsU",
              "3J98t1WpEZ73CNmQviecrnyiWrnqRhWNLy6i9xL6oQJ9"],
    wallet_count: 3, score: 93, surfaced: true, price_usd: 0.00187,
    tx: "5JellySampleTxSignature3333333333333333333333333333333",
    timestamp: "2026-12-04T14:05:00Z" },
];

const $ = (id) => document.getElementById(id);
const shortAddr = (a) => a.slice(0, 4) + "…" + a.slice(-4);
const esc = (s) => String(s).replace(/[&<>"']/g, (c) =>
  ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));

let feedEvents = [];
let gateCache = {};   // mint -> {gates, all_pass}
let prices = {};      // mint -> latest known price_usd
let mode = "offline";

/* ---------- mode badge / offline state ---------- */
function setMode(m, note) {
  mode = m;
  const badge = $("mode-badge");
  badge.classList.remove("live", "replay", "offline");
  badge.classList.add(m);
  $("mode-text").textContent =
    m === "live" ? "● LIVE" : m === "replay" ? "◐ REPLAY" : "○ FEED OFFLINE — REPLAY";
  $("offline-banner").classList.toggle("hidden", m !== "offline");
  if (note) $("mode-text").title = note;
}

/* ---------- feed ---------- */
function renderFeed() {
  const el = $("feed");
  if (!feedEvents.length) {
    el.innerHTML = '<p class="empty">No events yet.</p>';
    return;
  }
  el.innerHTML = feedEvents.map((e) => {
    const g = gateCache[e.mint];
    const tag = e.surfaced
      ? (g && !g.all_pass
        ? '<span class="skip-tag">SKIPPED — failed gates, see detail</span>'
        : '<span class="hot-tag">🔥 HOT SIGNAL</span>')
      : "";
    return `<article class="event${e.surfaced ? " hot" : ""}" data-mint="${esc(e.mint)}">
      <div class="event-top">
        <span><span class="symbol">${esc(e.symbol)}</span>
        <span class="${e.side === "BUY" ? "side-buy" : "side-sell"}">${e.side}</span>
        ${e.sol_amount} SOL · ${e.wallet_count} wallet${e.wallet_count > 1 ? "s" : ""}</span>
        <span class="score${e.surfaced ? " hot" : ""}">score ${e.score}</span>
      </div>
      <div class="event-meta">${esc(e.name)} · $${e.price_usd} ·
        ${new Date(e.timestamp).toLocaleString()} ·
        wallets ${e.wallets.map(shortAddr).join(", ")} ·
        <a href="https://solscan.io/tx/${esc(e.tx)}" target="_blank" rel="noopener">tx ↗</a></div>
      ${tag}
    </article>`;
  }).join("");
  el.querySelectorAll(".event").forEach((node) =>
    node.addEventListener("click", (ev) => {
      if (ev.target.tagName === "A") return;
      showTokenDetail(node.dataset.mint);
    }));
}

function renderSignals() {
  const hot = feedEvents.filter((e) => e.surfaced);
  $("signals").innerHTML = hot.length
    ? `<p class="hint">${hot.length} hot signal${hot.length > 1 ? "s" : ""} (score ≥ 70) right now.</p>`
    : '<p class="empty">No hot signals in the current window.</p>';
}

/* ---------- gates / token detail ---------- */
function gateHtml(g) {
  return `<div class="gates">${g.gates.map((r) => `
    <div class="gate ${r.passed ? "pass" : "fail"}">
      <span class="mark">${r.passed ? "✓" : "✕"}</span>
      <span class="gname">${r.id}. ${esc(r.name)}</span>
      <span class="gvalue">${esc(r.value)} · ${r.passed ? "PASS" : "FAIL"}</span>
      <span class="greason">${esc(r.reason)}</span>
    </div>`).join("")}</div>
  <p class="verdict ${g.all_pass ? "pass" : "fail"}">
    ${g.all_pass ? "✓ All 6 gates passed — paper-copyable." : "✕ Not paper-copyable — at least one gate failed."}
  </p>`;
}

async function fetchGates(mint) {
  if (gateCache[mint]) return gateCache[mint];
  try {
    const res = await fetch(`${API_BASE}/api/tokens/${mint}/gates`);
    if (!res.ok) return null;
    gateCache[mint] = await res.json();
    return gateCache[mint];
  } catch {
    return null; // offline: gates unavailable, detail still renders
  }
}

async function showTokenDetail(mint) {
  const e = feedEvents.find((x) => x.mint === mint);
  if (!e) return;
  $("detail-title").textContent = `${e.symbol} — ${e.name}`;
  const g = await fetchGates(mint);
  $("detail-body").innerHTML = `
    <p>Price <b>$${e.price_usd}</b> · score <b>${e.score}</b> ·
    ${e.wallet_count} wallet(s) bought ${e.sol_amount} SOL ·
    <a href="https://solscan.io/token/${esc(mint)}" target="_blank" rel="noopener">Solscan ↗</a></p>
    <p>Contract: <code>${esc(mint)}</code>
    <button class="btn small ghost" id="copy-mint">Copy</button></p>
    ${g ? gateHtml(g) : '<p class="empty">Gate results unavailable while the feed is offline.</p>'}
    ${g && g.all_pass
      ? `<button class="btn" id="paper-copy">Paper-copy 1 SOL</button>`
      : `<button class="btn" disabled title="Blocked: a gate failed">Paper-copy 1 SOL</button>`}
    <p class="fineprint">Paper trading only. Passing gates is not a recommendation. No financial advice.</p>`;
  $("copy-mint").addEventListener("click", () =>
    navigator.clipboard && navigator.clipboard.writeText(mint));
  const btn = $("paper-copy");
  if (btn) btn.addEventListener("click", () => paperBuy(e));
  $("detail-panel").scrollIntoView({ behavior: "smooth", block: "nearest" });
}

$("detail-close").addEventListener("click", () => {
  $("detail-title").textContent = "Token detail";
  $("detail-body").innerHTML =
    '<p class="empty">Click a token in the feed to see its price, holders and the six safety gates.</p>';
});

/* ---------- leaderboard ---------- */
function renderLeaderboard(wallets) {
  if (!wallets || !wallets.length) {
    $("leaderboard").innerHTML = '<p class="empty">Leaderboard unavailable while offline.</p>';
    return;
  }
  $("leaderboard").innerHTML = `<table>
    <thead><tr><th>#</th><th>Wallet</th><th class="num">Win rate</th>
    <th class="num">Profit</th><th class="num">Trades</th></tr></thead>
    <tbody>${wallets.slice(0, 10).map((w, i) => `
      <tr data-addr="${esc(w.address)}">
        <td>${i + 1}</td><td>${shortAddr(w.address)}</td>
        <td class="num">${(w.win_rate * 100).toFixed(1)}%</td>
        <td class="num">${(w.profit_rate * 100).toFixed(0)}%</td>
        <td class="num">${w.total_trades}</td>
      </tr>`).join("")}</tbody></table>
    <p class="fineprint">Ranked by profit rate. Stats from ave.ai, refreshed weekly (cached).</p>`;
  $("leaderboard").querySelectorAll("tr[data-addr]").forEach((row) =>
    row.addEventListener("click", () => {
      const w = wallets.find((x) => x.address === row.dataset.addr);
      if (w) alert(`${w.address}\nWin rate ${(w.win_rate * 100).toFixed(1)}% · ` +
        `Profit ${(w.profit_rate * 100).toFixed(0)}% · ${w.total_trades} trades · ` +
        `Last trade ${w.last_trade}\n\nFull wallet detail view lands in Week 2.`);
    }));
}

/* ---------- paper portfolio (localStorage) ---------- */
const PF_KEY = "smarttrail-portfolio-v1";
const PF_START = 10, PF_TRADE = 1, PF_CAP = 10, PF_TARGET = 5;

function loadPf() {
  try {
    const p = JSON.parse(localStorage.getItem(PF_KEY) || "null");
    if (p && Array.isArray(p.positions)) return p;
  } catch { /* corrupted storage -> fresh start */ }
  return { cash: PF_START, positions: [], closed: [], stopped: false };
}
function savePf(p) { localStorage.setItem(PF_KEY, JSON.stringify(p)); }

function paperBuy(e) {
  const p = loadPf();
  if (p.stopped) { alert("Paper target reached (+5 SOL) — portfolio stopped. Reset to start again."); return; }
  const deployed = p.positions.reduce((s, x) => s + x.sol, 0);
  if (deployed + PF_TRADE > PF_CAP) { alert("10 SOL deployment cap reached."); return; }
  if (p.cash < PF_TRADE) { alert("Not enough paper cash."); return; }
  p.cash -= PF_TRADE;
  p.positions.push({ mint: e.mint, symbol: e.symbol, entry: e.price_usd,
    sol: PF_TRADE, time: new Date().toISOString() });
  savePf(p);
  renderPortfolio();
}

function renderPortfolio() {
  const p = loadPf();
  const deployed = p.positions.reduce((s, x) => s + x.sol, 0);
  const value = p.positions.reduce((s, x) =>
    s + x.sol * ((prices[x.mint] || x.entry) / x.entry), 0);
  const pnl = value + p.cash - PF_START;
  $("pf-summary").innerHTML = `
    <span>Cash <b>${p.cash.toFixed(2)} SOL</b></span>
    <span>Deployed <b>${deployed.toFixed(2)} SOL</b></span>
    <span>Value <b>${(value + p.cash).toFixed(2)} SOL</b></span>
    <span>P&amp;L <b class="${pnl >= 0 ? "pnl-pos" : "pnl-neg"}">${pnl >= 0 ? "+" : ""}${pnl.toFixed(2)} SOL</b></span>
    ${p.stopped ? '<span><b>STOPPED — +5 SOL target hit</b></span>' : ""}`;
  $("positions").innerHTML = p.positions.length ? p.positions.map((x, i) => {
    const cur = prices[x.mint] || x.entry;
    const pct = ((cur / x.entry) - 1) * 100;
    return `<div class="pos"><b>${esc(x.symbol)}</b> · ${x.sol} SOL @ $${x.entry}
      → $${cur} · <span class="${pct >= 0 ? "pnl-pos" : "pnl-neg"}">${pct >= 0 ? "+" : ""}${pct.toFixed(1)}%</span>
      <button class="btn small ghost" data-sell="${i}">Paper-sell</button></div>`;
  }).join("") : '<p class="empty">No paper positions yet. Paper-copy a passed signal to start.</p>';
  $("positions").querySelectorAll("[data-sell]").forEach((b) =>
    b.addEventListener("click", () => {
      const pp = loadPf();
      const pos = pp.positions.splice(Number(b.dataset.sell), 1)[0];
      const cur = prices[pos.mint] || pos.entry;
      pp.cash += pos.sol * (cur / pos.entry);
      pp.closed.push({ ...pos, exit: cur, time: new Date().toISOString() });
      if (pp.cash + pp.positions.reduce((s, x) => s + x.sol * ((prices[x.mint] || x.entry) / x.entry), 0) - PF_START >= PF_TARGET) {
        pp.stopped = true;
        pp.positions = [];
        alert("Paper target reached: +5 SOL cumulative. All positions sold, portfolio stopped.");
      }
      savePf(pp);
      renderPortfolio();
    }));
}

$("pf-reset").addEventListener("click", () => {
  if (confirm("Reset the paper portfolio to 10 SOL?")) {
    localStorage.removeItem(PF_KEY);
    renderPortfolio();
  }
});

/* ---------- boot: backend first, bundled replay if unreachable ---------- */
async function boot() {
  $("api-base-label").textContent = API_BASE;
  renderPortfolio();
  let health = null;
  try {
    const res = await fetch(`${API_BASE}/api/health`, { signal: AbortSignal.timeout(5000) });
    if (res.ok) health = await res.json();
  } catch { /* offline — fall through to bundled replay */ }

  if (!health) {
    setMode("offline");
    feedEvents = BUNDLED_REPLAY;
    feedEvents.forEach((e) => { prices[e.mint] = e.price_usd; });
    renderFeed();
    renderSignals();
    renderLeaderboard(null);
    return;
  }

  setMode(health.mode === "live" ? "live" : "replay");
  try {
    const [feedRes, walRes] = await Promise.all([
      fetch(`${API_BASE}/api/feed?limit=50`),
      fetch(`${API_BASE}/api/wallets`),
    ]);
    const feed = await feedRes.json();
    feedEvents = feed.events || [];
    feedEvents.forEach((e) => { prices[e.mint] = e.price_usd; });
    // Pre-fetch gates for surfaced signals so SKIPPED tags render.
    await Promise.all(feedEvents.filter((e) => e.surfaced).map((e) => fetchGates(e.mint)));
    renderFeed();
    renderSignals();
    if (walRes.ok) renderLeaderboard((await walRes.json()).wallets);
    else renderLeaderboard(null);
  } catch {
    setMode("offline");
    feedEvents = BUNDLED_REPLAY;
    renderFeed();
    renderSignals();
    renderLeaderboard(null);
  }

  // SSE: live updates; a dropped stream just leaves the last good data.
  try {
    const es = new EventSource(`${API_BASE}/api/feed/stream`);
    es.addEventListener("buy", (ev) => {
      const e = JSON.parse(ev.data);
      if (!feedEvents.some((x) => x.id === e.id)) {
        feedEvents.unshift(e);
        prices[e.mint] = e.price_usd;
        renderFeed();
        renderSignals();
      }
    });
    es.onerror = () => { /* keep last good data; banner only if health fails */ };
  } catch { /* EventSource unsupported — static feed still renders */ }
}

boot();
