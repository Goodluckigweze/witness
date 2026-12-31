"""Write security_state.json from public sources. Read only.

Run on the same outside schedule as the rounds. Fetches the RISC
Zero advisory, the subtensor release list, the risc0-zkvm pin in
the subtensor lockfile, and the finney head and runtime version.
If a source fails, the field records the failure. Values are
never invented.
"""
import collections
import json
import os
import re
import time
import urllib.request

BASE = os.path.join(os.path.dirname(__file__), "..")
OUT = os.path.join(BASE, "security_state.json")
UA = {"User-Agent": "witness-security-snapshot"}
ARCHIVE_RPC = "https://archive.chain.opentensor.ai"
SCAN_BLOCKS = 720
# Labelled bridge custody and mirror accounts. TaoBridge label:
# Taostats exchange registry example names this coldkey
# "Taobridge". ForeverMoney contracts: official contract
# addresses page; SS58 mirrors use blake2_256("evm:" + h160),
# verified against the vault mirror ForeverMoney publishes.
BRIDGE_LABELS = {
    "5HiveMEoWPmQmBAb8v63bKPcFhgTGCmST1TVZNvPHSTKFLCv":
        ("taobridge", "TaoBridge custody"),
    "5D5NjAsz8fwaGVdHZW3zhA3846MercYspxbd4ZU8TJt9wba2":
        ("forevermoney", "ForeverMoney gateway mirror"),
    "5Gv8p6jx8CuVz9dhPvgq5EkNt119r6FV4FjHDv3PgEr1jaws":
        ("forevermoney", "ForeverMoney alpha vault mirror"),
    "5EsZCmcVaN74Czo2yTQ6Ctaarg1XHZ1MrqbS9wXsDZare8Ha":
        ("forevermoney", "ForeverMoney TAO pool mirror"),
}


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


def rpc_at(url, method, params=None):
    body = json.dumps({"id": 1, "jsonrpc": "2.0",
                       "method": method,
                       "params": params or []}).encode()
    req = urllib.request.Request(
        url, data=body,
        headers={"content-type": "application/json", **UA})
    with urllib.request.urlopen(req, timeout=30) as resp:
        data = json.load(resp)
    if "error" in data:
        raise RuntimeError(str(data["error"]))
    return data.get("result")


def rpc_batch(url, calls):
    """JSON-RPC batch, 50 per request, one retry per chunk."""
    results = []
    for start in range(0, len(calls), 50):
        chunk = calls[start:start + 50]
        last_error = None
        for _attempt in range(2):
            try:
                body = json.dumps([
                    {"id": i, "jsonrpc": "2.0", "method": m,
                     "params": p}
                    for i, (m, p) in enumerate(chunk)]).encode()
                req = urllib.request.Request(
                    url, data=body,
                    headers={"content-type": "application/json",
                             **UA})
                with urllib.request.urlopen(req, timeout=45) as resp:
                    data = json.load(resp)
                if isinstance(data, dict):
                    raise RuntimeError(str(data.get("error", data)))
                by_id = {item["id"]: item for item in data}
                results.extend(
                    by_id[i].get("result") if i in by_id
                    and "error" not in by_id[i] else None
                    for i in range(len(chunk)))
                last_error = None
                break
            except Exception as exc:  # retry once, then mark missing
                last_error = exc
        if last_error is not None:
            results.extend([None] * len(chunk))
    return results


def aggregate_events(block_events):
    """Pure aggregation over decoded System.Events lists.

    block_events: [(height, [event, ...]), ...]. Returns
    (migration, bridge) signal dicts without window metadata.
    Internal ForeverMoney hops between its own labelled mirrors
    are counted per account but excluded from external totals,
    so one bridged amount is never counted twice.
    """
    migration_counts = collections.Counter()
    migration_recent = []
    accounts = {}
    for address, (route, label) in BRIDGE_LABELS.items():
        accounts[address] = {
            "route": route, "label": label, "address": address,
            "in_count": 0, "in_rao": 0,
            "out_count": 0, "out_rao": 0}
    external = {"in_count": 0, "in_rao": 0,
                "out_count": 0, "out_rao": 0}
    for height, events in block_events:
        for event in events or []:
            module = event.get("module_id")
            name = event.get("event_id")
            attrs = event.get("attributes") or {}
            if module == "PqKeys":
                migration_counts[name] += 1
                migration_recent.append({
                    "block": height, "event": name,
                    "account": attrs.get("account"),
                    "extrinsic_idx": event.get("extrinsic_idx")})
            if module == "Balances" and name == "Transfer":
                src, dst = attrs.get("from"), attrs.get("to")
                amount = int(attrs.get("amount") or 0)
                if dst in accounts:
                    accounts[dst]["in_count"] += 1
                    accounts[dst]["in_rao"] += amount
                if src in accounts:
                    accounts[src]["out_count"] += 1
                    accounts[src]["out_rao"] += amount
                src_route = BRIDGE_LABELS.get(src, (None,))[0]
                dst_route = BRIDGE_LABELS.get(dst, (None,))[0]
                if dst_route and src_route != dst_route:
                    external["in_count"] += 1
                    external["in_rao"] += amount
                if src_route and dst_route != src_route:
                    external["out_count"] += 1
                    external["out_rao"] += amount
    for account in accounts.values():
        account["in_tao"] = account["in_rao"] / 1e9
        account["out_tao"] = account["out_rao"] / 1e9
        account["net_tao"] = account["in_tao"] - account["out_tao"]
    external["in_tao"] = external["in_rao"] / 1e9
    external["out_tao"] = external["out_rao"] / 1e9
    external["net_tao"] = external["in_tao"] - external["out_tao"]
    migration = {
        "event_counts": dict(migration_counts),
        "total_events": sum(migration_counts.values()),
        "recent": migration_recent[-10:],
    }
    bridge = {"accounts": list(accounts.values()),
              "external": external}
    return migration, bridge


def scan_chain_window(head_height):
    """Decode PqKeys and bridge transfer events over a window.

    Uses the public archive RPC and the runtime metadata codec
    from the full requirements. Raises on missing pieces; the
    caller labels the failure instead of inventing totals.
    """
    from bittensor._transport.codec import RuntimeCodec
    metadata = bytes.fromhex(
        rpc_at(ARCHIVE_RPC, "state_getMetadata")[2:])
    runtime = rpc_at(ARCHIVE_RPC, "state_getRuntimeVersion")
    codec = RuntimeCodec(
        metadata, spec_version=runtime["specVersion"],
        transaction_version=runtime["transactionVersion"],
        spec_name=runtime.get("specName", ""))
    heights = list(range(head_height - SCAN_BLOCKS + 1,
                         head_height + 1))
    hashes = rpc_batch(ARCHIVE_RPC, [
        ("chain_getBlockHash", [h]) for h in heights])
    entry = codec.storage_entry("System", "Events")
    events_key = "0x" + codec.storage_key(entry, []).hex()
    raw_events = rpc_batch(ARCHIVE_RPC, [
        ("state_getStorageAt", [events_key, h]) if h else
        ("chain_getHeader", []) for h in hashes])
    block_events = []
    scanned = 0
    for height, block_hash, raw in zip(heights, hashes,
                                       raw_events):
        if not block_hash or not raw:
            continue
        decoded = codec.decode(entry.value_type,
                               bytes.fromhex(raw[2:]))
        block_events.append((height, decoded))
        scanned += 1
    migration, bridge = aggregate_events(block_events)
    # Classify the extrinsic behind each recent PqKeys event.
    by_height = {}
    for item in migration["recent"]:
        by_height.setdefault(item["block"], []).append(item)
    for height, items in by_height.items():
        block_hash = rpc_at(ARCHIVE_RPC, "chain_getBlockHash",
                            [height])
        block = rpc_at(ARCHIVE_RPC, "chain_getBlock",
                       [block_hash])["block"]
        for item in items:
            idx = item.get("extrinsic_idx")
            if idx is None or idx >= len(block["extrinsics"]):
                continue
            try:
                decoded = codec.decode_extrinsic(
                    block["extrinsics"][idx])
                call = decoded.get("call") or {}
                item["call"] = (f"{call.get('call_module')}."
                                f"{call.get('call_function')}")
                item["signed"] = "signature" in decoded
            except Exception:
                item["call"] = "undecoded"
    window = {
        "from_block": heights[0], "to_block": heights[-1],
        "blocks_requested": SCAN_BLOCKS,
        "blocks_scanned": scanned,
        "complete": scanned == SCAN_BLOCKS,
        "approx_hours": round(SCAN_BLOCKS * 12 / 3600, 1),
        "source": "finney archive RPC System.Events, decoded "
                  "against runtime metadata",
        "runtime_spec": runtime["specVersion"],
    }
    return migration, bridge, window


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

    try:
        migration, bridge, window = scan_chain_window(
            chain["snapshot_height"])
        migration["state"] = "decoded from chain events"
        migration["window"] = window
        migration["detail"] = (
            "PqKeys events decoded from System.Events against "
            "runtime metadata over the scanned window. Recent "
            "events are classified by decoding their extrinsic. "
            "A bound commitment is a key authority change, not "
            "by itself proof of theft.")
        bridge["state"] = "measured for labelled routes"
        bridge["window"] = window
        bridge["detail"] = (
            "Native TAO transfers touching labelled TaoBridge "
            "custody and ForeverMoney mirror accounts. External "
            "totals exclude hops between ForeverMoney mirrors, "
            "so one amount is not counted twice. Other bridges "
            "are not covered, and a transfer into custody is "
            "bridge bound, not proof the far side paid out.")
        signals["key_migration"] = migration
        signals["bridge"] = bridge
    except Exception as exc:
        signals["key_migration"] = {
            "state": "scan failed",
            "detail": f"{type(exc).__name__}: {exc}",
        }
        signals["bridge"] = {
            "state": "scan failed",
            "detail": f"{type(exc).__name__}: {exc}",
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
            "Migration and bridge figures cover the scanned "
            "block window and labelled routes only. Other "
            "bridges and older blocks are outside the totals.",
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
            "https://docs.forevermoney.ai/contract-addresses",
            "https://docs2.taostats.io/api/exchange/get-exchange/",
            "https://archive.chain.opentensor.ai",
        ],
    }
    with open(OUT, "w") as fh:
        json.dump(snapshot, fh, indent=2)
    print(f"wrote {OUT} at {snapshot['generated_at']}")


if __name__ == "__main__":
    main()
