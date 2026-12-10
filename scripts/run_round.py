"""Run Witness rounds end to end and record the evidence.

Starts two canaries and three miners (two honest, one deliberate
liar, all ours and labelled), runs rounds against real targets
plus canaries, flips a canary down mid-run so the liar is caught
in the open, sets validator weights on testnet, and writes
state.json for the scoreboard.

Usage:
    python scripts/run_round.py --rounds 3 --set-weights
"""
import argparse
import json
import os
import sys
import threading
import time
from datetime import datetime, timezone

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

import uvicorn

from witness.canary import Canary, serve_canary
from witness.miner import HonestMiner, LiarMiner, make_miner_app
from witness.protocol import Target
from witness.targets import REAL_TARGETS
from witness.validator import Validator

STATE_PATH = os.path.join(os.path.dirname(__file__), "..", "state.json")

# Miner hotkeys registered on NetUID 701. Filled by
# scripts/register_neurons.py into neurons.json.
NEURONS_PATH = os.path.join(os.path.dirname(__file__), "..", "neurons.json")


def serve_app(app):
    config = uvicorn.Config(app, host="127.0.0.1", port=0,
                            log_level="error")
    server = uvicorn.Server(config)
    threading.Thread(target=server.run, daemon=True).start()
    while not server.started:
        time.sleep(0.05)
    port = server.servers[0].sockets[0].getsockname()[1]
    return server, f"http://127.0.0.1:{port}"


def load_state():
    try:
        with open(STATE_PATH) as fh:
            return json.load(fh)
    except (OSError, ValueError):
        return {"netuid": 701, "network": "Bittensor testnet",
                "rounds": [], "chain": {}}


def save_state(state):
    state["updated_at"] = datetime.now(timezone.utc).isoformat()
    with open(STATE_PATH, "w") as fh:
        json.dump(state, fh, indent=2)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--rounds", type=int, default=3)
    parser.add_argument("--set-weights", action="store_true")
    parser.add_argument("--flip-round", type=int, default=2,
                        help="round index (1-based) where canary A "
                             "goes down")
    args = parser.parse_args()

    canary_a = Canary("canary-a", state="up")
    canary_b = Canary("canary-b", state="up")
    servers = []
    _, url_a = serve_canary(canary_a)
    _, url_b = serve_canary(canary_b)
    canaries = {
        "svc-alpha-health": (Target("svc-alpha-health", url_a,
                                    difficulty=3.0), canary_a),
        "svc-beta-health": (Target("svc-beta-health", url_b,
                                   difficulty=3.0), canary_b),
    }

    miners = {
        "miner1": HonestMiner("miner1"),
        "miner2": HonestMiner("miner2"),
        "liar": LiarMiner("liar"),
    }
    endpoints = {}
    for miner_id, miner in miners.items():
        server, url = serve_app(make_miner_app(miner))
        servers.append(server)
        endpoints[miner_id] = url

    validator = Validator(targets=REAL_TARGETS, canaries=canaries)
    state = load_state()

    block_height = 0
    chain = None
    if args.set_weights:
        from witness import chain as chain_mod
        chain = chain_mod
        block_height = chain.block_height()

    for index in range(1, args.rounds + 1):
        if index == args.flip_round:
            print(f"flipping canary A down before round {index}")
            canary_a.flip("down")
        if chain:
            block_height = chain.block_height()
        record = validator.run_round(endpoints,
                                     block_height=block_height)
        print(f"round {index} {record['round_id']} "
              f"block {block_height}")
        for miner_id, m in record["miners"].items():
            print(f"  {miner_id}: score {m.get('round_score')} "
                  f"correct {m.get('correct')}/{m.get('checked')} "
                  f"canary_lies {m.get('canary_lies')} "
                  f"weight {record['weights'].get(miner_id)}")
        if chain and index == args.rounds:
            with open(NEURONS_PATH) as fh:
                neurons = json.load(fh)
            uid_weights = {}
            for miner_id, weight in record["weights"].items():
                uid = neurons[miner_id]["uid"]
                uid_weights[uid] = weight
            receipt = chain.set_weights(uid_weights)
            record["weight_tx"] = receipt
            print(f"  weights on chain: {receipt}")
            state["chain"] = {
                "block_height": chain.block_height(),
                "neurons": neurons,
            }
        record["canary_history"] = {
            "svc-alpha-health": canary_a.history,
            "svc-beta-health": canary_b.history,
        }
        state["rounds"].append(record)
        save_state(state)

    print(f"state written to {STATE_PATH}")
    for server in servers:
        server.should_exit = True


if __name__ == "__main__":
    main()
