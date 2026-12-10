"""Chain access for Witness on Bittensor testnet.

Thin wrapper over the bittensor SDK intent API. Testnet only:
the network is pinned here so no caller can accidentally point
this code at mainnet.
"""
import os

NETWORK = "test"
NETUID = 701
WALLET_NAME = "witness"
WALLET_PATH = os.path.expanduser("~/.bittensor/wallets")


def client():
    import bittensor as bt
    return bt.SyncClient(network=NETWORK,
                         policy=bt.Policy(max_fee_tao=0.1))


def wallet(hotkey):
    import bittensor as bt
    return bt.Wallet(name=WALLET_NAME, hotkey=hotkey, path=WALLET_PATH)


def block_height(cl=None):
    cl = cl or client()
    return cl.block


def neurons(cl=None):
    cl = cl or client()
    return cl.read("neurons", netuid=NETUID)


def uid_for_hotkey(hotkey_ss58, cl=None):
    for neuron in neurons(cl):
        if neuron.hotkey == hotkey_ss58:
            return neuron.uid
    return None


def set_weights(uid_weights, hotkey="validator", cl=None):
    """Set validator weights on chain. uid_weights: dict uid -> float.

    The subnet runs commit-reveal weights, so the SDK submits a
    timelock-encrypted commit that the chain reveals at the next
    reveal round. The returned receipt is the evidence.
    """
    import bittensor as bt
    cl = cl or client()
    uids = sorted(uid_weights.keys())
    weights = [uid_weights[u] for u in uids]
    result = cl.execute(
        bt.SetWeights(netuid=NETUID, uids=uids, weights=weights),
        wallet(hotkey),
    )
    return result.to_dict()
