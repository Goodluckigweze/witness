"""Register validator and miner hotkeys on NetUID 701 and stake
the validator. Waits for the burn price to decay below a ceiling
before each registration, because each registration pushes the
price back up. Testnet only, hard pinned in witness.chain.
"""
import json
import os
import sys
import time

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

import bittensor as bt

from witness.chain import NETUID, client, wallet

BURN_CEILING_TAO = 0.02
HOTKEYS = ["validator", "miner1", "miner2", "liar"]
OUT_PATH = os.path.join(os.path.dirname(__file__), "..", "neurons.json")


def burn_tao(cl):
    return float(str(cl.read("burn", netuid=NETUID)).replace("τ", ""))


def wait_for_burn(cl):
    while True:
        burn = burn_tao(cl)
        print(f"block {cl.block} burn {burn:.6f} test TAO")
        if burn <= BURN_CEILING_TAO:
            return burn
        time.sleep(30)


def main():
    cl = client()
    owner = wallet("owner")
    registered = {}
    try:
        with open(OUT_PATH) as fh:
            registered = json.load(fh)
    except (OSError, ValueError):
        pass
    for hotkey in HOTKEYS:
        if hotkey in registered:
            print(hotkey, "already registered", registered[hotkey])
            continue
        hotkey_ss58 = wallet(hotkey).hotkey.ss58_address
        existing = cl.read("uid", netuid=NETUID, hotkey_ss58=hotkey_ss58)
        if existing is not None:
            print(hotkey, "already on chain uid", existing)
            registered[hotkey] = {"uid": existing, "hotkey": hotkey_ss58,
                                  "tx": {"note": "registered in earlier run"}}
            with open(OUT_PATH, "w") as fh:
                json.dump(registered, fh, indent=2)
            continue
        wait_for_burn(cl)
        result = cl.execute(
            bt.BurnedRegister(netuid=NETUID, hotkey_ss58=hotkey_ss58),
            owner)
        print(hotkey, result.to_dict())
        if not result.success:
            print("registration failed, stopping")
            break
        uid = cl.read("uid", netuid=NETUID, hotkey_ss58=hotkey_ss58)
        registered[hotkey] = {"uid": uid, "hotkey": hotkey_ss58,
                              "tx": result.to_dict()}
        with open(OUT_PATH, "w") as fh:
            json.dump(registered, fh, indent=2)
    # Stake the validator so it holds a permit and can set weights.
    if "validator" in registered and "stake_tx" not in registered:
        result = cl.execute(
            bt.AddStake(hotkey_ss58=registered["validator"]["hotkey"],
                        netuid=NETUID, amount_tao=0.5,
                        slippage_protection=False),
            owner)
        print("stake", result.to_dict())
        registered["stake_tx"] = result.to_dict()
        with open(OUT_PATH, "w") as fh:
            json.dump(registered, fh, indent=2)
    print(json.dumps(registered, indent=2))


if __name__ == "__main__":
    main()
