"""Network reliability signals, read only.

Witness already attests whether subnet APIs are up. This module
adds the layer underneath: is the chain producing blocks, are
critical dependencies current with their security advisories, and
what changed in the runtime recently. Every value comes from a
committed snapshot written by scripts/security_snapshot.py, plus
one live block head read cached for a minute. Nothing here signs,
holds keys, or claims to prevent anything. It makes freshness
visible so operators can judge for themselves.
"""
import json
import os
import threading
import time
import urllib.request

BASE = os.path.join(os.path.dirname(__file__), "..")
SNAPSHOT_PATH = os.path.join(BASE, "security_state.json")
FINNEY_HTTP = "https://entrypoint-finney.opentensor.ai"
BLOCK_SECONDS = 12


def version_tuple(text):
    parts = []
    for piece in str(text).split("."):
        digits = "".join(ch for ch in piece if ch.isdigit())
        parts.append(int(digits) if digits else 0)
    return tuple(parts)


def dependency_verdict(pinned, fixed):
    """Compare a lockfile pin against an advisory fixed version."""
    if not pinned or not fixed:
        return {"state": "unknown",
                "detail": "pin or fixed version not recorded"}
    if version_tuple(pinned) >= version_tuple(fixed):
        return {"state": "current",
                "detail": f"pinned {pinned} meets fixed {fixed}"}
    return {"state": "behind",
            "detail": f"pinned {pinned} is below fixed {fixed}"}


def chain_verdict(height, snapshot_height, snapshot_age_seconds):
    """Judge block freshness against the snapshot height.

    Expected advance is one block per BLOCK_SECONDS. If the live
    head has not moved past the snapshot after several block
    times, the chain may be halted or the read may be stale.
    Either way the page says so instead of guessing.
    """
    if not height:
        return {"state": "unknown",
                "detail": "live block head could not be read"}
    if not snapshot_height or snapshot_age_seconds is None:
        return {"state": "live", "detail": f"head at {height}"}
    expected = snapshot_age_seconds / BLOCK_SECONDS
    advanced = height - snapshot_height
    if snapshot_age_seconds > 300 and advanced <= 0:
        return {"state": "stalled",
                "detail": f"head {height} has not advanced past "
                          f"the snapshot in "
                          f"{int(snapshot_age_seconds)} seconds"}
    if expected > 20 and advanced < expected * 0.5:
        return {"state": "slow",
                "detail": f"head advanced {advanced} blocks, "
                          f"about {int(expected)} expected"}
    return {"state": "live",
            "detail": f"head {height}, advanced {advanced} "
                      f"blocks since the snapshot"}


def advisory_age_days(published_at, now_epoch):
    if not published_at:
        return None
    try:
        stamp = time.mktime(time.strptime(
            published_at[:19], "%Y-%m-%dT%H:%M:%S")) - time.timezone
    except (ValueError, OverflowError):
        return None
    return max(0, int((now_epoch - stamp) // 86400))


def load_snapshot():
    try:
        with open(SNAPSHOT_PATH) as fh:
            return json.load(fh)
    except (OSError, ValueError):
        return {"generated_at": None, "signals": {},
                "timeline": [], "limits": []}


_live = {"height": None, "runtime": None, "checked_at": 0.0}
_lock = threading.Lock()


def _rpc(method):
    body = json.dumps({"id": 1, "jsonrpc": "2.0",
                       "method": method, "params": []}).encode()
    req = urllib.request.Request(
        FINNEY_HTTP, data=body,
        headers={"content-type": "application/json"})
    with urllib.request.urlopen(req, timeout=8) as resp:
        return json.load(resp).get("result")


def _refresh_live():
    try:
        header = _rpc("chain_getHeader") or {}
        height = int(header.get("number", "0x0"), 16)
        runtime = (_rpc("state_getRuntimeVersion") or {}).get(
            "specVersion")
    except Exception:
        return
    with _lock:
        _live["height"] = height
        _live["runtime"] = runtime
        _live["checked_at"] = time.time()


def live_chain():
    with _lock:
        stale = time.time() - _live["checked_at"] > 60
        current = dict(_live)
    if stale:
        # Synchronous: serverless instances freeze after the
        # response, so a background thread may never land.
        _refresh_live()
        with _lock:
            current = dict(_live)
    return current


def security_payload(now=None):
    now = now or time.time()
    snap = load_snapshot()
    signals = snap.get("signals", {})
    dep = signals.get("dependency", {})
    chain_snap = signals.get("chain", {})
    generated = snap.get("generated_at_epoch")
    age = (now - generated) if generated else None
    live = live_chain()
    payload = {
        "generated_at": snap.get("generated_at"),
        "snapshot_age_seconds": int(age) if age is not None else None,
        "dependency": dict(dep),
        "chain": dict(chain_snap),
        "releases": signals.get("releases", []),
        "key_migration": signals.get("key_migration", {}),
        "bridge": signals.get("bridge", {}),
        "timeline": snap.get("timeline", []),
        "limits": snap.get("limits", []),
        "sources": snap.get("sources", []),
    }
    payload["dependency"]["verdict"] = dependency_verdict(
        dep.get("pinned_version"), dep.get("fixed_version"))
    payload["dependency"]["advisory_age_days"] = advisory_age_days(
        dep.get("advisory_published_at"), now)
    payload["chain"]["live_height"] = live["height"]
    payload["chain"]["live_runtime"] = live["runtime"]
    payload["chain"]["verdict"] = chain_verdict(
        live["height"], chain_snap.get("snapshot_height"), age)
    return payload
