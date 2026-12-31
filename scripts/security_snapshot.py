"""Write security_state.json from public sources. Read only.

Run on the same outside schedule as the rounds. Fetches the RISC
Zero advisory, the subtensor release list, the risc0-zkvm pin in
the subtensor lockfile, and the finney head and runtime version.
If a source fails, the field records the failure. Values are
never invented.
"""
import json
import os
import re
import time
import urllib.request

BASE = os.path.join(os.path.dirname(__file__), "..")
OUT = os.path.join(BASE, "security_state.json")
UA = {"User-Agent": "witness-security-snapshot"}


def fetch_json(url):
    req = urllib.request.Request(url, headers=UA)
    with urllib.request.urlopen(req, timeout=20) as resp:
        return json.load(resp)


def fetch_text(url):
    req = urllib.request.Request(url, headers=UA)
    with urllib.request.urlopen(req, timeout=30) as resp:
        return resp.read().decode("utf-8", "replace")


def rpc(method):
    body = json.dumps({"id": 1, "jsonrpc": "2.0",
                       "method": method, "params": []}).encode()
    req = urllib.request.Request(
        "https://entrypoint-finney.opentensor.ai", data=body,
        headers={"content-type": "application/json", **UA})
    with urllib.request.urlopen(req, timeout=15) as resp:
        return json.load(resp).get("result")


def main():
    now = time.time()
    signals = {}

    dep = {"package": "risc0-zkvm",
           "advisory": "GHSA-2hwm-f3w3-mqh4",
           "fixed_version": "3.2.0"}
    try:
        adv = fetch_json(
            "https://api.github.com/repos/risc0/risc0/"
            "security-advisories/GHSA-2hwm-f3w3-mqh4")
        dep["advisory_published_at"] = adv.get("published_at")
        dep["advisory_summary"] = adv.get("summary")
        dep["advisory_url"] = adv.get("html_url")
        dep["severity"] = adv.get("severity")
    except Exception as exc:
        dep["advisory_error"] = f"{type(exc).__name__}: {exc}"
    try:
        lock = fetch_text(
            "https://raw.githubusercontent.com/opentensor/"
            "subtensor/main/Cargo.lock")
        match = re.search(
            r'name = "risc0-zkvm"\nversion = "([^"]+)"', lock)
        dep["pinned_version"] = match.group(1) if match else None
        dep["pin_source"] = ("opentensor/subtensor Cargo.lock "
                             "on main")
    except Exception as exc:
        dep["pinned_version"] = None
        dep["pin_error"] = f"{type(exc).__name__}: {exc}"
    dep["note"] = ("A pin below the fixed version is a freshness "
                   "flag, not proof of exposure. Exposure depends "
                   "on whether the affected verifier path is "
                   "enabled in the running runtime.")
    signals["dependency"] = dep

    try:
        releases = fetch_json(
            "https://api.github.com/repos/opentensor/subtensor/"
            "releases?per_page=5")
        signals["releases"] = [
            {"tag": r.get("tag_name"),
             "published_at": r.get("published_at"),
             "url": r.get("html_url")} for r in releases]
    except Exception as exc:
        signals["releases"] = []
        signals["releases_error"] = f"{type(exc).__name__}: {exc}"

    chain = {}
    try:
        header = rpc("chain_getHeader") or {}
        chain["snapshot_height"] = int(header.get("number", "0x0"), 16)
        runtime = rpc("state_getRuntimeVersion") or {}
        chain["runtime_spec"] = runtime.get("specVersion")
        chain["runtime_name"] = runtime.get("specName")
    except Exception as exc:
        chain["error"] = f"{type(exc).__name__}: {exc}"
    chain["source"] = "finney public RPC, read only"
    signals["chain"] = chain

    signals["key_migration"] = {
        "state": "watching runtime and releases",
        "detail": ("Proof based key migration is the path that "
                   "made dependency freshness load bearing in "
                   "December 2026. This page tracks the runtime "
                   "version and release cadence around it. It "
                   "does not decode migration extrinsics yet, so "
                   "it cannot count migration calls. That limit "
                   "is stated, not hidden."),
    }
    signals["bridge"] = {
        "state": "not measured",
        "detail": ("Bridge outflows are not measured here. "
                   "Public bridge totals need a labelled "
                   "address set we have not verified, and an "
                   "unlabelled total would mislead."),
    }

    snapshot = {
        "generated_at": time.strftime(
            "%Y-%m-%dT%H:%M:%SZ", time.gmtime(now)),
        "generated_at_epoch": now,
        "signals": signals,
        "timeline": [
            {"date": "2026-12-10",
             "event": "Post quantum key migration added, with a "
                      "proof based path verified by RISC Zero."},
            {"date": "2026-12-15",
             "event": "RISC Zero advisory GHSA-2hwm-f3w3-mqh4: "
                      "receipts could verify for false "
                      "statements in 3.1.0 and earlier. Fixed "
                      "in 3.2.0, no workaround."},
            {"date": "2026-12-29",
             "event": "Subtensor v604 still listed risc0-zkvm "
                      "3.1.0 in its dependencies."},
            {"date": "2026-12-30",
             "event": "Six wallets had keys replaced through "
                      "the proof path and five were emptied of "
                      "about 229,157 TAO. Block production "
                      "stopped for about eleven hours. Runtime "
                      "606 disabled proof based migration and "
                      "607 cleared the six bindings."},
            {"date": "2026-12-30",
             "event": "Chain resumed. About 91,000 TAO was "
                      "reported recovered, with restitution "
                      "pledged for the rest."},
        ],
        "limits": [
            "This page reports freshness and status. It does not "
            "prevent attacks and does not audit code.",
            "A dependency pin below a fixed version is a flag "
            "to investigate, not proof the running network is "
            "exploitable.",
            "Migration extrinsics are not decoded yet, and "
            "bridge outflows are not measured. Both gaps are "
            "labelled on the page.",
            "Snapshot fields refresh on the outside schedule. "
            "The live head is read at request time and cached "
            "for a minute.",
        ],
        "sources": [
            "https://github.com/risc0/risc0/security/advisories/"
            "GHSA-2hwm-f3w3-mqh4",
            "https://github.com/opentensor/subtensor/releases",
            "https://docs.taoswap.org/blog/"
            "bittensor-hack-december-2026/",
            "https://www.coindesk.com/tech/2026/12/30/bittensor-"
            "founder-pledges-to-repay-users-after-reported-usd36-"
            "million-tao-hack",
        ],
    }
    with open(OUT, "w") as fh:
        json.dump(snapshot, fh, indent=2)
    print(f"wrote {OUT} at {snapshot['generated_at']}")


if __name__ == "__main__":
    main()
