# Witness

Witness pays independent miners to prove, from many places at
once, whether a subnet API is actually up, so routers and subnet
owners stop trusting self-reported status pages.

Live on Bittensor testnet, NetUID 701. Mechanism specification:
[SPEC.md](SPEC.md), written before the code. Status and evidence:
[STATUS.md](STATUS.md).

## The problem in three sentences

Every subnet sells a service over an API and publishes its own
status, which is the seller grading its own homework. When a
subnet API dies, its status page commonly keeps saying fine, and
apps built on it break with no warning and no independent record
of when the failure started. Probing from one machine proves
almost nothing, because reachability is a distributed fact and
needs distributed witnesses.

## How lying is caught

Miners probe assigned targets once per round, commit a hash of
their observations with a secret salt, then reveal. Commitments
close before any reveal is visible, so there is nothing to copy,
and a reveal that does not match its commitment scores zero.

Validators score mechanically, three ways. First, secret canary
endpoints: the validator controls some endpoints, flips their
state without warning, and mixes them into the target list
unlabelled. A miner reporting a down canary as up is caught with
certainty, not by opinion. Second, agreement: the validator
re-probes real targets itself and scores miners against its own
ground truth, never against the crowd, so a colluding majority
cannot redefine the truth. Third, latency honesty: a reported
latency below the physically plausible floor for that target
scores zero, because the miner is claiming a measurement it
cannot have made.

After each round the validator publishes which targets were
canaries and what state each was in, so every punishment can be
audited after the fact.

## The scoring formula

For miner m in one round, with difficulty weights per target and
canaries carrying the most:

    raw(m) = sum over targets t of difficulty(t) * correct(m, t)
             + latency_bonus(m)          (capped at 10 percent)

    round_score(m) = raw(m) / max_possible * canary_penalty(m)

    canary_penalty(m) = 0.25 per canary contradiction,
                        zero after three

One proven lie costs more than one honest miss, because a miss
can be a network blip and a canary contradiction cannot. Weights
follow an exponential moving average of round scores,
ema = 0.7 * ema + 0.3 * round_score, normalised across miners.
A miner at zero gets weight zero. The implementation is
`score_miner` in [witness/scoring.py](witness/scoring.py), and
the tests are named so the mechanism can be read in the test
names.

## Gaming analysis

Copying another miner: impossible by construction. Commitments
close before reveals exist, and a changed reveal fails its hash.

Lazy reporting, always answering up: caught by down canaries,
and the penalty multiplier makes a lazy round worth a fraction
of an honest round. Canary states flip without warning, so no
fixed answer is safe.

Probing only easy targets: difficulty weights cap the score.
Flaky targets and canaries carry the weight.

Detecting canaries: the serious attack. Canaries are ordinary
endpoints with ordinary names, rotated regularly, flipped in
randomised timing and kind: down, slow, wrong body, wrong
status. Honest probing cannot tell a canary from a real target
and does not need to. Rotation raises the cost of detection
above the cost of honesty. It does not make detection
impossible, and we do not claim it does.

Collusion: scoring is against ground truth, not the crowd. A
group agreeing on a wrong answer scores zero together. A group
agreeing on the right answer had to probe to know it.

Sybil identities: registration burn makes each identity cost
something, and miners on one connection report correlated
latencies the scoreboard can show. Cluster discounting is
measured and displayed, not yet applied to weights. Sybil
resistance here is economic and statistical, not absolute. That
is true of every subnet.

Validator favouritism: canary states, flip history and re-probe
results are published after each round and the scoring code is
open, so any miner can recompute its own score. On testnet with
one validator that is transparency, not consensus. We say so
plainly.

Griefing targets: one probe per target per round, fixed timeout,
no retries, and a registry policy of endpoints whose owners want
attestation or public infrastructure built for load. Witness
must never become a denial of service with a token attached.

## Architecture

    validator assigns targets (real plus unlabelled canaries)
        |
        v
    miners probe once, commit hash, then reveal
        |
        v
    validator verifies: canary truth, own re-probes, latency
        |
        v
    scores -> EMA -> weights set on chain (commit-reveal)
        |
        v
    scoreboard publishes round, truths, weights, block height

Code layout: `witness/protocol.py` types and commitments,
`witness/probe.py` the probe engine, `witness/canary.py`
flippable canary endpoints, `witness/scoring.py` the formula
above, `witness/miner.py` miner service including the labelled
liar, `witness/validator.py` round orchestration,
`witness/chain.py` testnet chain access pinned to testnet,
`witness/scoreboard.py` the public page.

## Run a miner in five commands

    git clone <repo> && cd witness
    python3 -m venv venv && venv/bin/pip install -r requirements-full.txt
    venv/bin/python -m pytest tests/ -q
    venv/bin/uvicorn witness.scoreboard:app --port 8091
    venv/bin/python scripts/run_round.py --rounds 3

The last command runs a full local round: two canaries, two
honest miners, one deliberate liar, real targets, and a canary
flipped down mid-run so the liar is caught in the open. Add
`--set-weights` to set validator weights on testnet NetUID 701
with the project wallet.

## Judge verification checklist, five minutes

1. NetUID 701 resolves on a Bittensor testnet explorer, subnet
   active, owner coldkey
   5FZV6Ak6BEsyrR9w4NicWyHfeTkCFf2QpfwZcRjUjroiT9zy.
2. The scoreboard block height matches the chain within a tempo.
3. The scoring formula above matches `score_miner` in
   witness/scoring.py.
4. `pytest tests/ -q` passes, and the test names describe the
   mechanism.
5. A recorded round shows the liar miner caught by a canary with
   its weight cut, and the weight transaction on chain.
6. Limitations below are stated before you find them.

## Honest limitations

- One validator, ours, on testnet. Transparency is published
  data plus open code, not yet many-validator consensus.
- Our own miners, labelled as ours, including one deliberate
  liar run to prove punishment. No fake third parties, ever.
- The target list is small and hand picked. Registry governance
  is a policy, not a contract, at this stage.
- Sybil cluster discounting is measured, not yet applied.
- Attestation fees are designed in SPEC.md, not implemented.
- Tempo is 360 blocks, the chain minimum, so epochs run about
  every 72 minutes. Rounds run inside a tempo; weights reveal
  one epoch after commit under commit-reveal.

## Disclosure of pre-existing code

Built during the hackathon. The probe discipline, honest
labelling pattern and scoreboard approach reuse ideas from our
Subnet Router entry in this same hackathon, disclosed here as
the rules require. The mechanism, scoring, canary design and all
code in this repo are new.

## Roadmap to mainnet

Attestation fees per target per tempo, paid by subnet owners and
gateway operators who sell reliability. A consumer feed for
routers, with Subnet Router as first customer. Canary pools per
validator with rotation as a service. Sybil cluster discounting
in weights. Mainnet registration when the mechanism has survived
testnet scrutiny, funded by incubation or fees rather than hope.

## Hosted scoreboard

The scoreboard also runs on Vercel as a serverless FastAPI app.
It serves the committed public snapshot. Rounds run outside
Vercel on a schedule and commit fresh state, then Vercel
redeploys from the repository. The Codespace demo remains a
backup. Local chain work uses requirements-full.txt. The web
scoreboard uses the lighter requirements.txt.

## Network reliability page

The scoreboard now carries a network reliability page at
/security, with the same data at /api/security. It watches block
production, runtime version, recent releases, and whether a
critical dependency is current with its security advisory. The
December 2026 incident is the evidence for why advisory to
upgrade lag belongs on a reliability page. Snapshot fields come
from scripts/security_snapshot.py on the outside schedule. The
live head is read at request time. Limits are stated on the
page: it reports freshness, it does not prevent attacks.
Key migration events and labelled bridge flows are decoded
from System.Events over a 720 block window on the archive
RPC. TaoBridge custody is labelled by the Taostats registry.
ForeverMoney mirror accounts derive from its published
contracts. External bridge totals exclude hops between
ForeverMoney mirrors. Other bridges are not covered.
