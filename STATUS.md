# Witness status

Updated 10 December 2026. Track 1 Build a Subnet, 2026 Bittensor
Global Hackathon. Submit plan 11 January 2027.

## Chain evidence, Bittensor testnet

- NetUID 701, registered block 8631476, extrinsic 8631476-0007,
  cost exactly 1.0 test TAO, block hash
  0xd45b7273ab30e3f5d5702914ba4dc347a5ed5d6537d8cb9be405fbc650a0e5a2
- Owner coldkey 5FZV6Ak6BEsyrR9w4NicWyHfeTkCFf2QpfwZcRjUjroiT9zy,
  owner hotkey UID 0
- Activated by start_call, extrinsic 8631481-0007. Subnet state
  STARTED, subnet_is_active true.
- Hyperparameters: commit-reveal weights on, reveal period 1
  epoch, tempo 360 blocks (chain minimum, about 72 minutes),
  weights rate limit 100 blocks, min burn 0.0005 test TAO,
  max burn set to 0.5 test TAO (chain lower bound), burn
  half-life shortened to 10 blocks so neuron registration stays
  cheap for community miners.
- Neurons, all ours and labelled: validator UID 1 (extrinsic
  8631562-0007), miner1 UID 2 (8631566-0008), miner2 UID 3,
  liar UID 4 (8631590-0007). The liar is a deliberate liar run
  by us to prove punishment. No fake third parties.
- Validator staked 0.5 test TAO, extrinsic 8631579-0008, holding
  about 584 alpha at pool price. Validator permit reads false
  until the chain grants it at an epoch boundary; owner UID 0
  holds the permit meanwhile. ASSUMED permit arrives next epoch;
  settles by reading the metagraph after block 8631836 or so.
- Wallet balance after registration, neurons and stake: about
  2.45 test TAO. Testnet only. No mainnet, no real money.

## Round evidence

Local proof rounds, real targets plus two canaries, canary A
flipped down before round 2:

- Round 1: honest miners 8 of 8 correct, score 0.932. Liar
  2 of 8, score 0.409, weight 0.180.
- Round 2, canary down: honest 8 of 8, score 0.920. Liar caught
  with 1 canary lie, score 0.057, weight 0.098.
- Round 3: liar caught again, weight 0.068 and falling.

Weights on chain: set after round 3 at block 8631669, extrinsic
8631669-0007, block hash
0x03e3bf6f1e9d1bb8f61618b4bff410caaa6a835ae84c0d17c41c1f62dbccbc06.
Commit-reveal: timelocked commit by validator UID 1, reveal
round 34707133, reveals 10 December 2026 17:46 UTC (18:46 WAT).
Weights sent: miner1 UID 2 at 0.466, miner2 UID 3 at 0.466,
liar UID 4 at 0.068. The weights row reads empty until reveal,
which is commit-reveal working as designed. Rounds ran at blocks
8631665 to 8631667.

## Code

- SPEC.md mechanism spec, written before code.
- witness package: protocol, probe, canary, scoring, miner,
  validator, chain, scoreboard, targets.
- 10 tests passing, named for the mechanism. No live paid calls.
- README with formula, gaming analysis, judge checklist.
- DEMO_SCRIPT.md six shots. SUBMISSION_PACK.md form fields.
- Local git repo, two commits. Public GitHub repo not created;
  that waits for a fresh word from Goodluck. Creation plus push
  is one step once approved: create repo "witness", add remote,
  push main.
- Scoreboard serves locally on port 8091 with real state.
  Public hosting not up: needs a Codespace or equivalent plus a
  port flip by Goodluck, same as Subnet Router. Exact step when
  approved: create codespace from the public repo, run
  uvicorn witness.scoreboard:app --port 8091, flip port 8091
  public.

## Remaining user steps only

1. Approve public GitHub repo creation and push.
2. Codespace creation and port flip for the scoreboard, or
   approve another host.
3. Film and upload the demo video himself, same as Router,
   then HackQuest submission with the video link.
4. Nothing else. Registration, neurons, rounds, weights and
   packs are handled here.
