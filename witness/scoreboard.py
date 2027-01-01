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
  :root{
    color-scheme:light;
    --ink:#0e1726; --muted:#5a6a80; --faint:#8494ab;
    --bg:#f5f7fa; --card:#ffffff; --line:#e2e8f1;
    --teal:#0d9488; --blue:#2563eb; --violet:#7c3aed;
    --up:#15803d; --up-bg:#e8f6ec; --down:#c81e2b; --down-bg:#fdecec;
    --amber:#b45309; --amber-bg:#fdf3e3;
    --radius:18px;
    --shadow:0 1px 2px rgba(14,23,38,.04),0 12px 32px -16px rgba(14,23,38,.14);
  }
  *{box-sizing:border-box}
  html{scroll-behavior:smooth}
  body{
    margin:0;color:var(--ink);line-height:1.6;
    font-family:-apple-system,BlinkMacSystemFont,"Segoe UI",Roboto,
      "Helvetica Neue",Arial,sans-serif;
    background:
      radial-gradient(720px 420px at 12% -80px,rgba(13,148,136,.12),transparent 65%),
      radial-gradient(760px 460px at 92% -120px,rgba(124,58,237,.10),transparent 65%),
      var(--bg);
    -webkit-font-smoothing:antialiased;
  }
  a{color:var(--blue);text-decoration:none}
  a:hover{text-decoration:underline}
  code{font-family:ui-monospace,SFMono-Regular,Menlo,Consolas,monospace;
       font-size:.88em;background:#eef2f8;border:1px solid var(--line);
       border-radius:6px;padding:1px 6px;word-break:break-all}

  /* Sticky nav */
  .nav{position:sticky;top:0;z-index:50;
    background:rgba(245,247,250,.82);backdrop-filter:blur(14px);
    -webkit-backdrop-filter:blur(14px);
    border-bottom:1px solid rgba(226,232,241,.9)}
  .nav-in{max-width:1080px;margin:0 auto;padding:14px 24px;
    display:flex;align-items:center;justify-content:space-between;gap:16px}
  .brand{display:flex;align-items:center;gap:11px;color:var(--ink);
    font-weight:700;font-size:1.12rem;letter-spacing:-.02em}
  .brand:hover{text-decoration:none}
  .brand-mark{width:32px;height:32px;border-radius:10px;flex:none;
    display:grid;place-items:center;color:#fff;
    background:linear-gradient(135deg,var(--teal),var(--blue) 55%,var(--violet));
    box-shadow:0 6px 16px -6px rgba(37,99,235,.55)}
  .brand-mark svg{display:block}
  .brand small{display:block;font-weight:500;font-size:.72rem;
    color:var(--faint);letter-spacing:.06em;text-transform:uppercase}
  .nav-links{display:flex;gap:6px;background:#eaf0f7;border:1px solid var(--line);
    border-radius:99px;padding:4px}
  .nav-links a{padding:6px 16px;border-radius:99px;color:var(--muted);
    font-size:.92rem;font-weight:550;white-space:nowrap}
  .nav-links a:hover{text-decoration:none;color:var(--ink)}
  .nav-links a.active{background:#fff;color:var(--ink);box-shadow:var(--shadow)}

  .wrap{max-width:1080px;margin:0 auto;padding:0 24px 72px}

  /* Hero */
  .hero{padding:64px 0 40px;max-width:760px}
  .eyebrow{display:inline-flex;align-items:center;gap:8px;
    font-size:.78rem;font-weight:650;letter-spacing:.12em;
    text-transform:uppercase;color:var(--teal);
    background:rgba(13,148,136,.09);border:1px solid rgba(13,148,136,.25);
    border-radius:99px;padding:5px 14px;margin:0 0 22px}
  .eyebrow .dot{width:7px;height:7px;border-radius:50%;background:var(--teal);
    animation:pulse 2.2s ease-in-out infinite}
  @keyframes pulse{0%,100%{opacity:1}50%{opacity:.35}}
  h1{font-size:clamp(2.5rem,6vw,4rem);line-height:1.05;margin:0 0 20px;
    letter-spacing:-.035em;font-weight:800}
  .grad{background:linear-gradient(90deg,var(--teal),var(--blue),var(--violet),var(--teal));
    background-size:220% 100%;-webkit-background-clip:text;background-clip:text;
    color:transparent;animation:grad-shift 7s ease-in-out infinite}
  @keyframes grad-shift{0%,100%{background-position:0% 50%}50%{background-position:100% 50%}}
  .sub{font-size:1.14rem;color:var(--muted);margin:0;max-width:640px}
  .reveal{animation:rise .8s cubic-bezier(.22,.8,.3,1) both}
  .reveal.d1{animation-delay:.08s}.reveal.d2{animation-delay:.16s}
  .reveal.d3{animation-delay:.24s}
  @keyframes rise{from{opacity:0;filter:blur(10px);transform:translateY(16px)}
    to{opacity:1;filter:blur(0);transform:none}}

  /* Spotlight hover cards */
  .spot{position:relative;overflow:hidden}
  .spot::before{content:"";position:absolute;inset:0;pointer-events:none;
    background:radial-gradient(340px circle at var(--mx,50%) var(--my,50%),
      rgba(37,99,235,.10),transparent 65%);
    opacity:0;transition:opacity .35s ease}
  .spot:hover::before{opacity:1}

  /* Live meta stats */
  .meta{align-items:start;display:grid;grid-template-columns:repeat(auto-fit,minmax(168px,1fr));
    gap:14px;margin:0 0 56px}
  .stat{background:var(--card);border:1px solid var(--line);
    border-radius:var(--radius);padding:18px 20px;box-shadow:var(--shadow)}
  .stat .k{font-size:.74rem;font-weight:650;letter-spacing:.1em;
    text-transform:uppercase;color:var(--faint);margin:0 0 6px}
  .stat .v{font-size:1.32rem;font-weight:750;letter-spacing:-.02em;
    font-variant-numeric:tabular-nums;word-break:break-word}
  .stat .v.small{font-size:1rem;padding-top:5px}
  .meta .loading{grid-column:1/-1;color:var(--muted)}

  section{margin:0 0 56px}
  .sec-head{display:flex;align-items:baseline;justify-content:space-between;
    gap:16px;flex-wrap:wrap;margin:0 0 18px}
  h2{font-size:1.55rem;letter-spacing:-.025em;margin:0;font-weight:750}
  .sec-head .hint{color:var(--faint);font-size:.92rem;margin:0}
  .note{color:var(--muted);font-size:.96rem}
  .panel{background:var(--card);border:1px solid var(--line);
    border-radius:var(--radius);box-shadow:var(--shadow);padding:26px}

  /* Targets */
  .round-line{color:var(--muted);margin:0 0 18px;font-size:.97rem}
  .targets{display:flex;flex-wrap:wrap;gap:9px;margin:0 0 24px;padding:0;list-style:none}
  .target{display:inline-flex;align-items:center;gap:8px;
    border:1px solid var(--line);background:#fbfcfe;border-radius:99px;
    padding:6px 14px 6px 11px;font-size:.9rem;font-weight:550}
  .target .dot{width:8px;height:8px;border-radius:50%;flex:none}
  .target .dot.up{background:var(--up)} .target .dot.down{background:var(--down)}
  .tag{font-size:.7rem;font-weight:700;letter-spacing:.05em;
    text-transform:uppercase;border-radius:99px;padding:2px 9px;white-space:nowrap}
  .tag.canary{background:var(--amber-bg);color:var(--amber);
    border:1px solid rgba(180,83,9,.3)}
  .tag.liar{background:var(--down-bg);color:var(--down);
    border:1px solid rgba(200,30,43,.3)}
  .up{color:var(--up);font-weight:650} .down{color:var(--down);font-weight:650}

  /* Miner table */
  .table-wrap{overflow-x:auto;border:1px solid var(--line);
    border-radius:14px;background:#fff}
  table{width:100%;border-collapse:collapse;font-size:.97rem;min-width:560px}
  th,td{text-align:left;padding:14px 18px;vertical-align:middle}
  thead th{font-size:.74rem;text-transform:uppercase;letter-spacing:.09em;
    color:var(--faint);background:#f8fafc;border-bottom:1px solid var(--line)}
  tbody tr{border-bottom:1px solid #edf1f7;transition:background .2s ease}
  tbody tr:last-child{border-bottom:0}
  tbody tr:hover{background:#f8fbff}
  td{font-variant-numeric:tabular-nums}
  td.miner{font-weight:650}
  .scorebar{display:block;height:5px;border-radius:99px;background:#e8eef6;
    margin-top:7px;overflow:hidden;max-width:130px}
  .scorebar i{display:block;height:100%;border-radius:99px;
    background:linear-gradient(90deg,var(--teal),var(--blue))}
  .lie{color:var(--down);font-weight:700}
  .tx{margin:18px 0 0;color:var(--muted);font-size:.93rem}

  /* How it works */
  .steps{align-items:start;display:grid;grid-template-columns:repeat(auto-fit,minmax(220px,1fr));
    gap:14px;margin:0 0 14px}
  .step{background:var(--card);border:1px solid var(--line);
    border-radius:var(--radius);padding:24px;box-shadow:var(--shadow)}
  .step .n{font-size:.82rem;font-weight:800;letter-spacing:.08em;
    background:linear-gradient(90deg,var(--teal),var(--violet));
    -webkit-background-clip:text;background-clip:text;color:transparent;
    margin:0 0 12px}
  .step h3{margin:0 0 8px;font-size:1.06rem;letter-spacing:-.015em}
  .step p{margin:0;color:var(--muted);font-size:.94rem}
  .honesty{border:1px solid rgba(180,83,9,.35);background:#fffaf1;
    border-radius:var(--radius);padding:22px 26px}
  .honesty h3{margin:0 0 6px;font-size:1.02rem}
  .honesty p{margin:0;color:#6b5a3e;font-size:.95rem}

  footer{border-top:1px solid var(--line);padding:26px 0 0;
    color:var(--faint);font-size:.9rem;display:flex;gap:14px;
    flex-wrap:wrap;justify-content:space-between}

  @media (max-width:640px){
    .nav-in{padding:12px 16px}
    .brand small{display:none}
    .brand{font-size:1rem;gap:8px;flex:none}
    .brand-mark{width:28px;height:28px;border-radius:8px}
    .nav-links{gap:2px;padding:3px}
    .nav-links a{padding:5px 10px;font-size:.82rem}
    .sec-head .hint{flex-basis:100%}
    .wrap{padding:0 16px 56px}
    .hero{padding:42px 0 32px}
    .panel{padding:20px 16px}
    .meta{grid-template-columns:1fr 1fr;margin-bottom:44px}
    section{margin-bottom:44px}
    /* Table becomes stacked rows: no sideways scroll, no overflow */
    .table-wrap{overflow:visible;border:0;background:transparent}
    table{min-width:0}
    thead{display:none}
    tbody tr{display:block;border:1px solid var(--line);border-radius:14px;
      background:#fff;padding:8px 16px;margin:0 0 12px}
    td{display:flex;align-items:center;justify-content:space-between;
      gap:14px;padding:9px 0;border-bottom:1px solid #f0f3f8;text-align:right}
    td:last-child{border-bottom:0}
    td::before{content:attr(data-label);font-size:.72rem;font-weight:650;
      text-transform:uppercase;letter-spacing:.08em;color:var(--faint);
      text-align:left}
    td.miner{font-size:1.05rem;justify-content:flex-start;text-align:left}
    td.miner .tag{margin-left:auto}
    td.miner::before{content:""}
    .scorebar{margin-left:auto}
  }
  @media (prefers-reduced-motion:reduce){
    *,*::before,*::after{animation:none!important;transition:none!important}
    html{scroll-behavior:auto}
  }
</style>
</head>
<body>
<header class="nav">
  <div class="nav-in">
    <a class="brand" href="/">
      <span class="brand-mark" aria-hidden="true">
        <svg width="18" height="18" viewBox="0 0 24 24" fill="none">
          <path d="M2.5 12S6 5.5 12 5.5 21.5 12 21.5 12 18 18.5 12 18.5 2.5 12 2.5 12Z"
            stroke="currentColor" stroke-width="2" stroke-linejoin="round"/>
          <circle cx="12" cy="12" r="3.2" fill="currentColor"/>
        </svg>
      </span>
      <span>Witness<small>Uptime attestation</small></span>
    </a>
    <nav class="nav-links" aria-label="Pages">
      <a href="/" class="active" aria-current="page">Scoreboard</a>
      <a href="/security">Network reliability</a>
    </nav>
  </div>
</header>

<main class="wrap">
  <div class="hero">
    <p class="eyebrow reveal"><span class="dot"></span>Live on Bittensor testnet</p>
    <h1 class="reveal d1">Is it actually <span class="grad">up?</span></h1>
    <p class="sub reveal d2">Witness pays independent miners to prove, from
    many places at once, whether a subnet API is really up, so routers and
    subnet owners stop trusting self-reported status pages.</p>
  </div>

  <div class="meta reveal d3" id="meta">
    <p class="loading note">Loading live state.</p>
  </div>

  <section aria-labelledby="round-h">
    <div class="sec-head">
      <h2 id="round-h">Latest round</h2>
      <p class="hint">Scores and weights, exactly as set on chain.</p>
    </div>
    <div class="panel spot" id="round"><p class="note">Loading.</p></div>
  </section>

  <section aria-labelledby="how-h">
    <div class="sec-head">
      <h2 id="how-h">How it works</h2>
      <p class="hint">Commit first. Reveal after. Lies cost the round.</p>
    </div>
    <div class="steps">
      <div class="step spot"><p class="n">01</p><h3>Probe</h3>
        <p>Miners check each target API from their own vantage point and
        record what they actually saw.</p></div>
      <div class="step spot"><p class="n">02</p><h3>Commit</h3>
        <p>Each miner commits a hash of their observations before any
        reveal is visible. No copying the room.</p></div>
      <div class="step spot"><p class="n">03</p><h3>Reveal and score</h3>
        <p>Validators score reveals against secret canary endpoints
        flipped without warning, plus their own re-probes.</p></div>
      <div class="step spot"><p class="n">04</p><h3>Weights on chain</h3>
        <p>A miner caught lying about a canary takes a penalty multiplier
        on the whole round. Final weights are set on chain.</p></div>
    </div>
    <div class="honesty">
      <h3>Nothing here is dressed up</h3>
      <p>Canaries are labelled after the round, with their true state, so
      every punishment can be audited. The liar miner is ours, run on
      purpose, and labelled as a liar wherever it appears. Block height
      and round times are printed so freshness can be checked against
      the chain.</p>
    </div>
  </section>

  <footer>
    <span>Witness, uptime attestation subnet.</span>
    <span>Real rounds, real chain state. <a href="/security">Network reliability</a></span>
  </footer>
</main>

<script>
function esc(s){return String(s??"").replace(/[&<>"]/g,
  c=>({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;"}[c]));}
function fmtDate(v){
  const d=new Date(v); if(isNaN(d)) return v||"unknown";
  const mon=["Jan","Feb","Mar","Apr","May","Jun","Jul","Aug","Sep","Oct","Nov","Dec"];
  const pad=n=>String(n).padStart(2,"0");
  return d.getUTCDate()+" "+mon[d.getUTCMonth()]+" "+d.getUTCFullYear()+
    " · "+pad(d.getUTCHours())+":"+pad(d.getUTCMinutes())+" UTC";
}
function num(v){return (v===null||v===undefined)?"unknown":
  Number(v).toLocaleString("en-US");}
document.addEventListener("pointermove",e=>{
  const el=e.target.closest(".spot"); if(!el) return;
  const r=el.getBoundingClientRect();
  el.style.setProperty("--mx",((e.clientX-r.left)/r.width*100)+"%");
  el.style.setProperty("--my",((e.clientY-r.top)/r.height*100)+"%");
});
function stat(k,v,small){
  return "<div class='stat spot'><p class='k'>"+esc(k)+"</p>"+
    "<div class='v"+(small?" small":"")+"'>"+esc(v)+"</div></div>";
}
async function refresh() {
  const state = await (await fetch("/api/state")).json();
  const chain = state.chain || {};
  document.getElementById("meta").innerHTML =
    stat("Network", state.network || "unknown", true) +
    stat("NetUID", state.netuid ?? "unknown") +
    stat("Block", num(chain.block_height)) +
    stat("Rounds recorded", (state.rounds || []).length) +
    stat("Updated", fmtDate(state.updated_at), true);
  const rounds = state.rounds || [];
  const round = rounds[rounds.length - 1];
  if (!round) {
    document.getElementById("round").innerHTML =
      "<p class='note'>No rounds recorded yet.</p>";
    return;
  }
  const truths = round.truths || {};
  let html = "<p class='round-line'>Round <code>" + esc(round.round_id) +
    "</code> at block <b>" + esc(num(round.block_height)) + "</b>. " +
    "Targets and their true state, canaries labelled:</p>";
  html += "<ul class='targets'>" + (round.targets || []).map(t => {
      const truth = truths[t.target_id] || {};
      return "<li class='target'><span class='dot " +
        (truth.is_up ? "up" : "down") + "'></span>" + esc(t.target_id) +
        (truth.is_canary ? "<span class='tag canary'>canary</span>" : "") +
        "<span class='" + (truth.is_up ? "up" : "down") + "'>" +
        (truth.is_up ? "up" : "down") + "</span></li>";
    }).join("") + "</ul>";
  html += "<div class='table-wrap'><table><thead><tr><th>Miner</th>" +
    "<th>Score</th><th>Correct</th><th>Canary lies</th><th>Weight</th>" +
    "</tr></thead><tbody>";
  const weights = round.weights || {};
  for (const [miner, m] of Object.entries(round.miners || {})) {
    const w = Number(weights[miner] ?? 0);
    const score = Number(m.round_score ?? 0);
    const lies = Number(m.canary_lies ?? 0);
    html += "<tr><td class='miner' data-label='Miner'>" + esc(miner) +
      (miner.includes("liar") ?
        " <span class='tag liar'>deliberate liar, ours</span>" : "") +
      "</td><td data-label='Score'><span>" + score.toFixed(3) +
      "<span class='scorebar'><i style='width:" +
      Math.max(0, Math.min(100, score * 100)).toFixed(1) +
      "%'></i></span></span></td><td data-label='Correct'>" +
      esc(m.correct ?? 0) + " / " + esc(m.checked ?? 0) +
      "</td><td data-label='Canary lies' class='" +
      (lies > 0 ? "lie" : "") + "'>" + lies +
      "</td><td data-label='Weight'>" + w.toFixed(3) + "</td></tr>";
  }
  html += "</tbody></table></div>";
  if (round.weight_tx) {
    html += "<p class='tx'>Weights set on chain: extrinsic <code>" +
      esc(round.weight_tx.extrinsic_id) + "</code>, block hash <code>" +
      esc(String(round.weight_tx.block_hash ?? "").slice(0, 18)) +
      "...</code></p>";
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
  :root{
    color-scheme:light;
    --ink:#0e1726; --muted:#5a6a80; --faint:#8494ab;
    --bg:#f5f7fa; --card:#ffffff; --line:#e2e8f1;
    --teal:#0d9488; --blue:#2563eb; --violet:#7c3aed;
    --up:#15803d; --up-bg:#e8f6ec; --down:#c81e2b; --down-bg:#fdecec;
    --amber:#b45309; --amber-bg:#fdf3e3;
    --radius:18px;
    --shadow:0 1px 2px rgba(14,23,38,.04),0 12px 32px -16px rgba(14,23,38,.14);
  }
  *{box-sizing:border-box}
  html{scroll-behavior:smooth}
  body{
    margin:0;color:var(--ink);line-height:1.6;
    font-family:-apple-system,BlinkMacSystemFont,"Segoe UI",Roboto,
      "Helvetica Neue",Arial,sans-serif;
    background:
      radial-gradient(720px 420px at 12% -80px,rgba(13,148,136,.12),transparent 65%),
      radial-gradient(760px 460px at 92% -120px,rgba(124,58,237,.10),transparent 65%),
      var(--bg);
    -webkit-font-smoothing:antialiased;
  }
  a{color:var(--blue);text-decoration:none;word-break:break-all}
  a:hover{text-decoration:underline}
  code{font-family:ui-monospace,SFMono-Regular,Menlo,Consolas,monospace;
       font-size:.86em;background:#eef2f8;border:1px solid var(--line);
       border-radius:6px;padding:1px 6px;word-break:break-all}

  .nav{position:sticky;top:0;z-index:50;
    background:rgba(245,247,250,.82);backdrop-filter:blur(14px);
    -webkit-backdrop-filter:blur(14px);
    border-bottom:1px solid rgba(226,232,241,.9)}
  .nav-in{max-width:1080px;margin:0 auto;padding:14px 24px;
    display:flex;align-items:center;justify-content:space-between;gap:16px}
  .brand{display:flex;align-items:center;gap:11px;color:var(--ink);
    font-weight:700;font-size:1.12rem;letter-spacing:-.02em}
  .brand:hover{text-decoration:none}
  .brand-mark{width:32px;height:32px;border-radius:10px;flex:none;
    display:grid;place-items:center;color:#fff;
    background:linear-gradient(135deg,var(--teal),var(--blue) 55%,var(--violet));
    box-shadow:0 6px 16px -6px rgba(37,99,235,.55)}
  .brand-mark svg{display:block}
  .brand small{display:block;font-weight:500;font-size:.72rem;
    color:var(--faint);letter-spacing:.06em;text-transform:uppercase}
  .nav-links{display:flex;gap:6px;background:#eaf0f7;border:1px solid var(--line);
    border-radius:99px;padding:4px}
  .nav-links a{padding:6px 16px;border-radius:99px;color:var(--muted);
    font-size:.92rem;font-weight:550;white-space:nowrap;word-break:normal}
  .nav-links a:hover{text-decoration:none;color:var(--ink)}
  .nav-links a.active{background:#fff;color:var(--ink);box-shadow:var(--shadow)}

  .wrap{max-width:1080px;margin:0 auto;padding:0 24px 72px}
  .hero{padding:64px 0 40px;max-width:780px}
  .eyebrow{display:inline-flex;align-items:center;gap:8px;
    font-size:.78rem;font-weight:650;letter-spacing:.12em;
    text-transform:uppercase;color:var(--teal);
    background:rgba(13,148,136,.09);border:1px solid rgba(13,148,136,.25);
    border-radius:99px;padding:5px 14px;margin:0 0 22px}
  .eyebrow .dot{width:7px;height:7px;border-radius:50%;background:var(--teal);
    animation:pulse 2.2s ease-in-out infinite}
  @keyframes pulse{0%,100%{opacity:1}50%{opacity:.35}}
  h1{font-size:clamp(2.4rem,6vw,3.8rem);line-height:1.06;margin:0 0 20px;
    letter-spacing:-.035em;font-weight:800}
  .grad{background:linear-gradient(90deg,var(--teal),var(--blue),var(--violet),var(--teal));
    background-size:220% 100%;-webkit-background-clip:text;background-clip:text;
    color:transparent;animation:grad-shift 7s ease-in-out infinite}
  @keyframes grad-shift{0%,100%{background-position:0% 50%}50%{background-position:100% 50%}}
  .sub{font-size:1.13rem;color:var(--muted);margin:0;max-width:660px}
  .reveal{animation:rise .8s cubic-bezier(.22,.8,.3,1) both}
  .reveal.d1{animation-delay:.08s}.reveal.d2{animation-delay:.16s}
  .reveal.d3{animation-delay:.24s}
  @keyframes rise{from{opacity:0;filter:blur(10px);transform:translateY(16px)}
    to{opacity:1;filter:blur(0);transform:none}}

  .spot{position:relative;overflow:hidden}
  .spot::before{content:"";position:absolute;inset:0;pointer-events:none;
    background:radial-gradient(340px circle at var(--mx,50%) var(--my,50%),
      rgba(37,99,235,.10),transparent 65%);
    opacity:0;transition:opacity .35s ease}
  .spot:hover::before{opacity:1}

  .meta{align-items:start;display:grid;grid-template-columns:repeat(auto-fit,minmax(200px,1fr));
    gap:14px;margin:0 0 48px}
  .stat{background:var(--card);border:1px solid var(--line);
    border-radius:var(--radius);padding:18px 20px;box-shadow:var(--shadow)}
  .stat .k{font-size:.74rem;font-weight:650;letter-spacing:.1em;
    text-transform:uppercase;color:var(--faint);margin:0 0 6px}
  .stat .v{font-size:1.32rem;font-weight:750;letter-spacing:-.02em;
    font-variant-numeric:tabular-nums;word-break:break-word}
  .stat .v.small{font-size:1rem;padding-top:5px}
  .meta .loading{grid-column:1/-1;color:var(--muted)}

  section{margin:0 0 52px}
  .sec-head{display:flex;align-items:baseline;justify-content:space-between;
    gap:16px;flex-wrap:wrap;margin:0 0 18px}
  h2{font-size:1.5rem;letter-spacing:-.025em;margin:0;font-weight:750}
  .sec-head .hint{color:var(--faint);font-size:.92rem;margin:0}
  .note{color:var(--muted);font-size:.95rem}

  .cards{align-items:start;display:grid;grid-template-columns:1fr 1fr;gap:14px}
  .card{background:var(--card);border:1px solid var(--line);
    border-radius:var(--radius);padding:24px 26px;box-shadow:var(--shadow)}
  .card.wide{grid-column:1/-1}
  .card h3{margin:0 0 10px;font-size:1.08rem;letter-spacing:-.015em;
    display:flex;align-items:center;gap:10px;flex-wrap:wrap}
  .card p{margin:0 0 10px;font-size:.97rem}
  .card p:last-child{margin-bottom:0}
  .card ul{margin:10px 0 0;padding:0;list-style:none}
  .card li{padding:8px 0;border-top:1px solid #eef2f7;font-size:.93rem;
    color:var(--muted)}
  .pill{font-size:.7rem;font-weight:750;letter-spacing:.06em;
    text-transform:uppercase;border-radius:99px;padding:3px 11px;
    border:1px solid var(--line);color:var(--muted);background:#f4f7fb}
  .pill.behind,.pill.stalled{color:var(--down);background:var(--down-bg);
    border-color:rgba(200,30,43,.3)}
  .pill.current,.pill.live{color:var(--up);background:var(--up-bg);
    border-color:rgba(21,128,61,.3)}
  .pill.slow,.pill.unknown{color:var(--amber);background:var(--amber-bg);
    border-color:rgba(180,83,9,.3)}

  .panel{background:var(--card);border:1px solid var(--line);
    border-radius:var(--radius);box-shadow:var(--shadow);padding:26px}
  .panel p{margin:0;color:var(--muted);font-size:1rem;max-width:760px}

  .timeline{margin:0;padding:0;list-style:none;position:relative}
  .timeline::before{content:"";position:absolute;left:7px;top:8px;bottom:8px;
    width:2px;border-radius:2px;
    background:linear-gradient(180deg,var(--teal),var(--blue),var(--violet));
    opacity:.45}
  .timeline li{position:relative;padding:10px 0 10px 36px;color:var(--muted);
    font-size:.97rem}
  .timeline li::before{content:"";position:absolute;left:2px;top:18px;
    width:12px;height:12px;border-radius:50%;background:#fff;
    border:3px solid var(--blue)}
  .timeline b{color:var(--ink);font-variant-numeric:tabular-nums}

  .cols{align-items:start;display:grid;grid-template-columns:1fr 1fr;gap:14px}
  .plain-list{margin:0;padding:0;list-style:none}
  .plain-list li{padding:9px 0;border-top:1px solid #eef2f7;
    color:var(--muted);font-size:.95rem}
  .plain-list li:first-child{border-top:0;padding-top:0}

  footer{border-top:1px solid var(--line);padding:26px 0 0;
    color:var(--faint);font-size:.9rem;display:flex;gap:14px;
    flex-wrap:wrap;justify-content:space-between}

  @media (max-width:760px){
    .cards,.cols{grid-template-columns:1fr}
  }
  @media (max-width:640px){
    .nav-in{padding:12px 16px}
    .brand small{display:none}
    .brand{font-size:1rem;gap:8px;flex:none}
    .brand-mark{width:28px;height:28px;border-radius:8px}
    .nav-links{gap:2px;padding:3px}
    .nav-links a{padding:5px 10px;font-size:.82rem}
    .sec-head .hint{flex-basis:100%}
    .wrap{padding:0 16px 56px}
    .hero{padding:42px 0 32px}
    .meta{margin-bottom:40px}
    .card,.panel{padding:20px 18px}
    section{margin-bottom:42px}
  }
  @media (prefers-reduced-motion:reduce){
    *,*::before,*::after{animation:none!important;transition:none!important}
    html{scroll-behavior:auto}
  }
</style>
</head>
<body>
<header class="nav">
  <div class="nav-in">
    <a class="brand" href="/">
      <span class="brand-mark" aria-hidden="true">
        <svg width="18" height="18" viewBox="0 0 24 24" fill="none">
          <path d="M2.5 12S6 5.5 12 5.5 21.5 12 21.5 12 18 18.5 12 18.5 2.5 12 2.5 12Z"
            stroke="currentColor" stroke-width="2" stroke-linejoin="round"/>
          <circle cx="12" cy="12" r="3.2" fill="currentColor"/>
        </svg>
      </span>
      <span>Witness<small>Uptime attestation</small></span>
    </a>
    <nav class="nav-links" aria-label="Pages">
      <a href="/">Scoreboard</a>
      <a href="/security" class="active" aria-current="page">Network reliability</a>
    </nav>
  </div>
</header>

<main class="wrap">
  <div class="hero">
    <p class="eyebrow reveal"><span class="dot"></span>Network reliability</p>
    <h1 class="reveal d1">Freshness, made <span class="grad">visible.</span></h1>
    <p class="sub reveal d2">Witness attests whether subnet APIs are up.
    This page watches the layer underneath: block production, runtime
    version, and whether critical dependencies are current with their
    security advisories, so operators judge for themselves. It does not
    prevent attacks.</p>
  </div>

  <div class="meta reveal d3" id="meta">
    <p class="loading note">Loading signals.</p>
  </div>

  <section aria-labelledby="signals-h">
    <div class="sec-head">
      <h2 id="signals-h">Signals</h2>
      <p class="hint">Measured in public, limits stated below.</p>
    </div>
    <div class="cards" id="cards"><p class="note">Loading.</p></div>
  </section>

  <section aria-labelledby="why-h">
    <div class="sec-head"><h2 id="why-h">Why dependency freshness is load bearing</h2></div>
    <div class="panel spot">
      <p>In December 2026 a proof based key migration path made one
      library version decisive. The advisory and fix were public for
      fifteen days before forged proofs replaced keys on six wallets.
      The lesson is not fear. It is that advisory to upgrade lag is a
      measurable reliability signal, so we measure it in public.</p>
    </div>
  </section>

  <section aria-labelledby="timeline-h">
    <div class="sec-head">
      <h2 id="timeline-h">Incident timeline, as evidence</h2>
    </div>
    <div class="panel spot"><div id="timeline"></div></div>
  </section>

  <section>
    <div class="cols">
      <div>
        <div class="sec-head"><h2>Limits</h2></div>
        <div class="panel spot"><div id="limits"></div></div>
      </div>
      <div>
        <div class="sec-head"><h2>Sources</h2></div>
        <div class="panel spot"><div id="sources"></div></div>
      </div>
    </div>
  </section>

  <footer>
    <span>Witness, uptime attestation subnet.</span>
    <span><a href="/">Back to the scoreboard</a></span>
  </footer>
</main>

<script>
function esc(s){return String(s??"").replace(/[&<>"]/g,
  c=>({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;"}[c]));}
function safeHref(u){
  const s=String(u??"");
  return /^https?:\\/\\//i.test(s) ? esc(s) : "#";
}
function fmtDate(v){
  const d=new Date(v); if(isNaN(d)) return v||"unknown";
  const mon=["Jan","Feb","Mar","Apr","May","Jun","Jul","Aug","Sep","Oct","Nov","Dec"];
  const pad=n=>String(n).padStart(2,"0");
  return d.getUTCDate()+" "+mon[d.getUTCMonth()]+" "+d.getUTCFullYear()+
    " · "+pad(d.getUTCHours())+":"+pad(d.getUTCMinutes())+" UTC";
}
function num(v){return (v===null||v===undefined)?"unknown":
  Number(v).toLocaleString("en-US");}
document.addEventListener("pointermove",e=>{
  const el=e.target.closest(".spot"); if(!el) return;
  const r=el.getBoundingClientRect();
  el.style.setProperty("--mx",((e.clientX-r.left)/r.width*100)+"%");
  el.style.setProperty("--my",((e.clientY-r.top)/r.height*100)+"%");
});
function stat(k,v,small){
  return "<div class='stat spot'><p class='k'>"+esc(k)+"</p>"+
    "<div class='v"+(small?" small":"")+"'>"+esc(v)+"</div></div>";
}
async function refresh(){
  const d = await (await fetch("/api/security")).json();
  const dep=d.dependency||{}, ch=d.chain||{};
  document.getElementById("meta").innerHTML =
    stat("Snapshot", fmtDate(d.generated_at), true)+
    stat("Live head", num(ch.live_height))+
    stat("Runtime", ch.live_runtime??ch.runtime_spec??"unknown");
  const dv=dep.verdict||{}, cv=ch.verdict||{};
  let html="";
  html+="<div class='card spot'><h3>Dependency freshness"+
    "<span class='pill "+esc(dv.state)+"'>"+esc(dv.state)+"</span></h3>"+
    "<p><code>"+esc(dep.package)+"</code> pinned <b>"+esc(dep.pinned_version)+
    "</b> in "+esc(dep.pin_source)+". Advisory <a href='"+
    safeHref(dep.advisory_url)+"'>"+esc(dep.advisory)+"</a> ("+
    esc(dep.severity)+", published "+esc(fmtDate(dep.advisory_published_at))+", "+
    esc(dep.advisory_age_days)+" days ago) fixed in <b>"+
    esc(dep.fixed_version)+"</b>.</p>"+
    "<p class='note'>"+esc(dep.advisory_summary)+". "+esc(dv.detail)+
    ". "+esc(dep.note)+"</p></div>";
  html+="<div class='card spot'><h3>Chain status"+
    "<span class='pill "+esc(cv.state)+"'>"+esc(cv.state)+"</span></h3>"+
    "<p>"+esc(cv.detail)+". Snapshot height "+esc(num(ch.snapshot_height))+
    ", runtime "+esc(ch.runtime_name)+" "+esc(ch.runtime_spec)+".</p>"+
    "<p class='note'>Source: "+esc(ch.source)+
    ". A stalled head can mean a halt or a stale read. The page flags "+
    "it either way.</p></div>";
  const km=d.key_migration||{}, kw=km.window||{};
  html+="<div class='card spot'><h3>Key migration</h3><p><b>"+esc(km.state)+
    "</b> · "+esc(num(km.total_events))+" PqKeys events in blocks "+
    esc(num(kw.from_block))+" to "+esc(num(kw.to_block))+" ("+
    esc(kw.blocks_scanned)+"/"+esc(kw.blocks_requested)+
    " scanned, about "+esc(kw.approx_hours)+" hours)</p>"+
    "<p class='note'>"+esc(Object.entries(km.event_counts||{})
      .map(([k,v])=>k+": "+v).join(", ")||"No PqKeys events in window")+
    ". "+esc(km.detail)+"</p>"+
    ((km.recent||[]).length?"<ul>"+km.recent.map(x=>"<li>Block "+
      esc(num(x.block))+" · "+esc(x.event)+" · "+
      esc(x.call||"call not classified")+" · <code>"+esc(x.account)+
      "</code></li>").join("")+"</ul>":"")+"</div>";
  const br=d.bridge||{}, bw=br.window||{}, bx=br.external||{};
  html+="<div class='card spot'><h3>Bridge flows, labelled routes</h3><p><b>"+
    esc(br.state)+"</b> · bridge bound "+esc(Number(bx.in_tao||0).toFixed(3))+
    " TAO in "+esc(bx.in_count||0)+" transfers, returned "+
    esc(Number(bx.out_tao||0).toFixed(3))+" TAO in "+esc(bx.out_count||0)+
    ", net "+esc(Number(bx.net_tao||0).toFixed(3))+" TAO, blocks "+
    esc(num(bw.from_block))+" to "+esc(num(bw.to_block))+"</p><ul>"+
    (br.accounts||[]).map(a=>"<li>"+esc(a.label)+" <code>"+esc(a.address)+
      "</code>: in "+esc(Number(a.in_tao).toFixed(3))+" TAO ("+
      esc(a.in_count)+"), out "+esc(Number(a.out_tao).toFixed(3))+" ("+
      esc(a.out_count)+"), net "+esc(Number(a.net_tao).toFixed(3))+
      "</li>").join("")+"</ul>"+
    "<p class='note'>"+esc(br.detail)+"</p></div>";
  html+="<div class='card wide spot'><h3>Recent runtime releases</h3><ul>"+
    (d.releases||[]).map(r=>"<li><a href='"+safeHref(r.url)+"'>"+
      esc(r.tag)+"</a> · "+esc(fmtDate(r.published_at))+"</li>").join("")+
    "</ul></div>";
  document.getElementById("cards").innerHTML=html;
  document.getElementById("timeline").innerHTML="<ul class='timeline'>"+
    (d.timeline||[]).map(x=>"<li><b>"+esc(x.date)+"</b> · "+
      esc(x.event)+"</li>").join("")+"</ul>";
  document.getElementById("limits").innerHTML="<ul class='plain-list'>"+
    (d.limits||[]).map(x=>"<li>"+esc(x)+"</li>").join("")+"</ul>";
  document.getElementById("sources").innerHTML="<ul class='plain-list'>"+
    (d.sources||[]).map(x=>"<li><a href='"+safeHref(x)+"'>"+esc(x)+
      "</a></li>").join("")+"</ul>";
}
refresh(); setInterval(refresh,60000);
</script>
</body>
</html>
"""
