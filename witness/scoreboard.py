"""The public scoreboard. One page, no build step, real data only.

Block height and round times are printed so freshness can be
checked against the chain. Canaries are labelled as canaries
after the round. The liar miner is labelled as a liar. Anything
simulated would be labelled simulated; nothing here is.
"""
import json
import os
import threading
import time

from fastapi import FastAPI
from fastapi.responses import HTMLResponse, JSONResponse

BASE = os.path.join(os.path.dirname(__file__), "..")
STATE_PATH = os.environ.get(
    "WITNESS_STATE", os.path.join(BASE, "state.json"))
# Public snapshot committed with the repo, so a fresh checkout or
# Codespace serves the recorded rounds. It holds public chain data
# only: hotkeys, extrinsics, scores and weights. No keys.
SNAPSHOT_PATH = os.path.join(BASE, "scoreboard_state.json")

app = FastAPI(title="Witness scoreboard")

_live_block = {"height": None, "checked_at": 0.0}
_live_lock = threading.Lock()


def _refresh_live_block():
    """Read the current testnet block height. Read only, no wallet."""
    try:
        from witness.chain import block_height
        height = block_height()
    except Exception:
        return
    with _live_lock:
        _live_block["height"] = height
        _live_block["checked_at"] = time.time()


def load_state():
    for path in (STATE_PATH, SNAPSHOT_PATH):
        try:
            with open(path) as fh:
                state = json.load(fh)
            break
        except (OSError, ValueError):
            continue
    else:
        state = {"netuid": 701, "network": "Bittensor testnet",
                 "rounds": [], "chain": {}}
    # Keep the block height live. Refresh in the background at most
    # once a minute so the page never waits on the chain. Until the
    # first read lands, the recorded snapshot height is shown.
    with _live_lock:
        height = _live_block["height"]
        stale = time.time() - _live_block["checked_at"] > 60
    if stale:
        threading.Thread(target=_refresh_live_block,
                         daemon=True).start()
        with _live_lock:
            _live_block["checked_at"] = time.time()
    if height:
        state.setdefault("chain", {})["block_height"] = height
        state["chain"]["block_source"] = "live testnet read"
    return state


@app.get("/api/state")
def api_state():
    return JSONResponse(load_state())


@app.get("/", response_class=HTMLResponse)
def index():
    return HTMLResponse(PAGE)


PAGE = """<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Witness: uptime attestation subnet</title>
<style>
  :root { color-scheme: light dark; }
  body { font-family: -apple-system, "Segoe UI", Roboto, sans-serif;
         margin: 0 auto; max-width: 880px; padding: 24px 16px 64px;
         line-height: 1.55; }
  h1 { font-size: 1.9rem; margin: 0 0 4px; }
  .sub { opacity: .75; margin: 0 0 20px; }
  .meta { display: flex; flex-wrap: wrap; gap: 8px 20px;
          border: 1px solid #8884; border-radius: 10px;
          padding: 12px 16px; margin-bottom: 20px; font-size: .95rem; }
  .meta b { font-variant-numeric: tabular-nums; }
  table { width: 100%; border-collapse: collapse; margin: 8px 0 28px;
          font-size: .95rem; }
  th, td { text-align: left; padding: 8px 10px;
           border-bottom: 1px solid #8883; vertical-align: top; }
  th { font-size: .8rem; text-transform: uppercase;
       letter-spacing: .04em; opacity: .7; }
  .up { color: #1a7f37; font-weight: 600; }
  .down { color: #cf222e; font-weight: 600; }
  .tag { font-size: .75rem; border: 1px solid #8886; border-radius: 99px;
         padding: 1px 8px; margin-left: 6px; white-space: nowrap; }
  .lie { color: #cf222e; font-weight: 600; }
  h2 { font-size: 1.25rem; margin: 32px 0 4px; }
  .note { opacity: .75; font-size: .92rem; }
  code { font-size: .9em; }
</style>
</head>
<body>
<h1>Witness</h1>
<p class="sub">Witness pays independent miners to prove, from many
places at once, whether a subnet API is actually up, so routers and
subnet owners stop trusting self-reported status pages.</p>

<div class="meta" id="meta">Loading live state.</div>

<h2>Latest round</h2>
<div id="round"><p class="note">Loading.</p></div>

<h2>How to read this page</h2>
<p class="note">Miners commit a hash of their probe observations
before any reveal is visible, then reveal. Validators score against
secret canary endpoints flipped without warning, plus their own
re-probes. A miner caught lying about a canary takes a penalty
multiplier on the whole round. Weights below are set on chain.
Canaries are labelled after the round, with their true state, so
every punishment can be audited. The liar miner is ours, run on
purpose, and labelled.</p>

<script>
async function refresh() {
  const state = await (await fetch("/api/state")).json();
  const chain = state.chain || {};
  document.getElementById("meta").innerHTML =
    "<span>Network <b>" + state.network + "</b></span>" +
    "<span>NetUID <b>" + state.netuid + "</b></span>" +
    "<span>Block <b>" + (chain.block_height ?? "unknown") + "</b></span>" +
    "<span>Rounds recorded <b>" + state.rounds.length + "</b></span>" +
    "<span>Updated <b>" + (state.updated_at || "unknown") + "</b></span>";
  const round = state.rounds[state.rounds.length - 1];
  if (!round) {
    document.getElementById("round").innerHTML =
      "<p class='note'>No rounds recorded yet.</p>";
    return;
  }
  let html = "<p class='note'>Round <code>" + round.round_id +
    "</code> at block <b>" + round.block_height + "</b>. Targets: " +
    round.targets.map(t => {
      const truth = round.truths[t.target_id] || {};
      return t.target_id +
        (truth.is_canary ? "<span class='tag'>canary</span>" : "") +
        " <span class='" + (truth.is_up ? "up" : "down") + "'>" +
        (truth.is_up ? "up" : "down") + "</span>";
    }).join(", ") + "</p>";
  html += "<table><tr><th>Miner</th><th>Score</th><th>Correct</th>" +
    "<th>Canary lies</th><th>Weight</th></tr>";
  for (const [miner, m] of Object.entries(round.miners)) {
    const w = round.weights[miner] ?? 0;
    html += "<tr><td>" + miner +
      (miner.includes("liar") ? "<span class='tag'>deliberate liar, ours</span>" : "") +
      "</td><td>" + (m.round_score ?? 0).toFixed(3) + "</td><td>" +
      (m.correct ?? 0) + " / " + (m.checked ?? 0) + "</td><td class='" +
      ((m.canary_lies ?? 0) > 0 ? "lie" : "") + "'>" +
      (m.canary_lies ?? 0) + "</td><td>" + w.toFixed(3) + "</td></tr>";
  }
  html += "</table>";
  if (round.weight_tx) {
    html += "<p class='note'>Weights set on chain: extrinsic <code>" +
      round.weight_tx.extrinsic_id + "</code>, block hash <code>" +
      String(round.weight_tx.block_hash).slice(0, 18) + "...</code></p>";
  }
  document.getElementById("round").innerHTML = html;
}
refresh();
setInterval(refresh, 30000);
</script>
</body>
</html>
"""
