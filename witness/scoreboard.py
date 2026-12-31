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


@app.get("/api/security")
def api_security():
    from witness.security import security_payload
    return JSONResponse(security_payload())


@app.get("/security", response_class=HTMLResponse)
def security_page():
    return HTMLResponse(SECURITY_PAGE)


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
<nav class="note"><a href="/">Scoreboard</a> · <a href="/security">Network reliability</a></nav>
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

SECURITY_PAGE = """<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Witness: network reliability</title>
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
  .card { border: 1px solid #8884; border-radius: 10px;
          padding: 14px 16px; margin: 12px 0; }
  .card h2 { margin: 0 0 6px; font-size: 1.1rem; }
  .pill { font-size: .75rem; border: 1px solid #8886;
          border-radius: 99px; padding: 1px 8px; margin-left: 6px; }
  .behind, .stalled { color: #cf222e; font-weight: 600; }
  .current, .live { color: #1a7f37; font-weight: 600; }
  .slow, .unknown { color: #b45309; font-weight: 600; }
  .note { opacity: .75; font-size: .92rem; }
  li { margin: 6px 0; }
  code { font-size: .9em; }
</style>
</head>
<body>
<nav class="note"><a href="/">Scoreboard</a> · <a href="/security">Network reliability</a></nav>
<h1>Network reliability</h1>
<p class="sub">Witness attests whether subnet APIs are up. This
page watches the layer underneath: block production, runtime
version, and whether critical dependencies are current with
their security advisories. Freshness made visible, so operators
judge for themselves. It does not prevent attacks.</p>
<div class="meta" id="meta">Loading signals.</div>
<div id="cards"><p class="note">Loading.</p></div>
<h2>Why dependency freshness is load bearing</h2>
<p class="note">In December 2026 a proof based key migration
path made one library version decisive. The advisory and fix
were public for fifteen days before forged proofs replaced keys
on six wallets. The lesson is not fear. It is that advisory to
upgrade lag is a measurable reliability signal, so we measure
it in public.</p>
<div id="timeline"></div>
<h2>Limits</h2>
<div id="limits"></div>
<h2>Sources</h2>
<div id="sources"></div>
<script>
function esc(s){return String(s??"").replace(/[&<>"]/g,c=>({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;"}[c]));}
async function refresh(){
  const d = await (await fetch("/api/security")).json();
  const dep=d.dependency||{}, ch=d.chain||{};
  document.getElementById("meta").innerHTML =
    "<span>Snapshot <b>"+esc(d.generated_at||"unknown")+"</b></span>"+
    "<span>Live head <b>"+esc(ch.live_height??"unknown")+"</b></span>"+
    "<span>Runtime <b>"+esc(ch.live_runtime??ch.runtime_spec??"unknown")+"</b></span>";
  const dv=dep.verdict||{}, cv=ch.verdict||{};
  let html="";
  html+="<div class='card'><h2>Dependency freshness<span class='pill "+esc(dv.state)+"'>"+esc(dv.state)+"</span></h2>"+
    "<p><code>"+esc(dep.package)+"</code> pinned <b>"+esc(dep.pinned_version)+"</b> in "+esc(dep.pin_source)+
    ". Advisory <a href='"+esc(dep.advisory_url)+"'>"+esc(dep.advisory)+"</a> ("+esc(dep.severity)+
    ", published "+esc(dep.advisory_published_at)+", "+esc(dep.advisory_age_days)+" days ago) fixed in <b>"+esc(dep.fixed_version)+"</b>.</p>"+
    "<p class='note'>"+esc(dep.advisory_summary)+". "+esc(dv.detail)+". "+esc(dep.note)+"</p></div>";
  html+="<div class='card'><h2>Chain status<span class='pill "+esc(cv.state)+"'>"+esc(cv.state)+"</span></h2>"+
    "<p>"+esc(cv.detail)+". Snapshot height "+esc(ch.snapshot_height)+", runtime "+esc(ch.runtime_name)+" "+esc(ch.runtime_spec)+".</p>"+
    "<p class='note'>Source: "+esc(ch.source)+". A stalled head can mean a halt or a stale read. The page flags it either way.</p></div>";
  const km=d.key_migration||{}, kw=km.window||{};
  html+="<div class='card'><h2>Key migration</h2><p><b>"+esc(km.state)+"</b> · "+esc(km.total_events??"unknown")+" PqKeys events in blocks "+esc(kw.from_block)+" to "+esc(kw.to_block)+" ("+esc(kw.blocks_scanned)+"/"+esc(kw.blocks_requested)+" scanned, about "+esc(kw.approx_hours)+" hours)</p>"+
    "<p class='note'>"+esc(Object.entries(km.event_counts||{}).map(([k,v])=>k+": "+v).join(", ")||"No PqKeys events in window")+". "+esc(km.detail)+"</p>"+
    ((km.recent||[]).length?"<ul>"+km.recent.map(x=>"<li>Block "+esc(x.block)+" · "+esc(x.event)+" · "+esc(x.call||"call not classified")+" · <code>"+esc(x.account)+"</code></li>").join("")+"</ul>":"")+"</div>";
  const br=d.bridge||{}, bw=br.window||{}, bx=br.external||{};
  html+="<div class='card'><h2>Bridge flows, labelled routes</h2><p><b>"+esc(br.state)+"</b> · bridge bound "+esc(Number(bx.in_tao||0).toFixed(3))+" TAO in "+esc(bx.in_count||0)+" transfers, returned "+esc(Number(bx.out_tao||0).toFixed(3))+" TAO in "+esc(bx.out_count||0)+", net "+esc(Number(bx.net_tao||0).toFixed(3))+" TAO, blocks "+esc(bw.from_block)+" to "+esc(bw.to_block)+"</p><ul>"+
    (br.accounts||[]).map(a=>"<li>"+esc(a.label)+" <code>"+esc(a.address)+"</code>: in "+esc(Number(a.in_tao).toFixed(3))+" TAO ("+esc(a.in_count)+"), out "+esc(Number(a.out_tao).toFixed(3))+" ("+esc(a.out_count)+"), net "+esc(Number(a.net_tao).toFixed(3))+"</li>").join("")+"</ul>"+
    "<p class='note'>"+esc(br.detail)+"</p></div>";
  html+="<div class='card'><h2>Recent runtime releases</h2><ul>"+
    (d.releases||[]).map(r=>"<li><a href='"+esc(r.url)+"'>"+esc(r.tag)+"</a> · "+esc(r.published_at)+"</li>").join("")+"</ul></div>";
  document.getElementById("cards").innerHTML=html;
  document.getElementById("timeline").innerHTML="<h2>Incident timeline, as evidence</h2><ul>"+
    (d.timeline||[]).map(x=>"<li><b>"+esc(x.date)+"</b> · "+esc(x.event)+"</li>").join("")+"</ul>";
  document.getElementById("limits").innerHTML="<ul>"+
    (d.limits||[]).map(x=>"<li>"+esc(x)+"</li>").join("")+"</ul>";
  document.getElementById("sources").innerHTML="<ul>"+
    (d.sources||[]).map(x=>"<li><a href='"+esc(x)+"'>"+esc(x)+"</a></li>").join("")+"</ul>";
}
refresh(); setInterval(refresh,60000);
</script>
</body>
</html>
"""
