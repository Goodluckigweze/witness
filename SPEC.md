# Witness: mechanism specification

Written 10 December 2026, before the code, for the 2026 Bittensor
Global Hackathon, Track 1 Build a Subnet. This document is the
contract the prototype is judged against. Where the code and this
spec disagree, that is a bug in one of them and we say so.

## The use case in one sentence

Witness pays independent miners to prove, from many places at
once, whether a subnet API is actually up, so routers and subnet
owners stop trusting self-reported status pages.

## The problem

Every Bittensor subnet sells a service over an API: inference,
search, storage, data. Each subnet also publishes its own status,
and that status is the seller grading its own homework. When a
subnet API dies, its status page commonly keeps saying fine. We
met this ourselves building Subnet Router: one well known subnet
inference API answers 410 Gone, permanently dead, and another
subnet service has announced its public API closes on 1 January
2027 with new developer keys already shut. Apps built on either
broke with no warning and no independent record of when the
failure started.

Probing from one machine proves almost nothing. An endpoint can
be up for you and down for everyone else, or down for you because
of your own network. Reachability is a distributed fact, so it
needs distributed witnesses. That is the whole reason this is a
subnet and not a script.

Theme fit, in the organiser's words: "Decentralized storage and
compute: Verify compute or storage availability and execution
integrity without central trust", with a secondary fit to
"Consensus and economic design: Build reward and scoring
mechanisms that resist collusion, Sybil attacks, and
weight-copying."

## The commodity

The commodity is attested probe observations: signed, timestamped
statements of the form "endpoint X answered with status S in L
milliseconds, and the response fingerprint was F", made by many
independent miners in the same round, scored mechanically, and
published so other software can consume them. The dashboard is a
window onto the commodity. It is not the commodity.

Consumers are routers and gateways deciding where to send
traffic, subnet owners who want to prove uptime before claiming
emissions, and investors checking whether a subnet they fund is
alive. Our own Subnet Router is the first consumer.

## Roles

Miners probe. Each round a miner receives a list of targets,
fetches each one, and reports what it saw. A miner needs no GPU,
no stake and no special hardware. It needs a network connection
that is genuinely its own, because where it probes from is part
of the evidence.

Validators referee. A validator assigns targets, collects miner
reports, checks them against ground truth it can verify itself,
scores every miner, and sets weights on chain each tempo. A
validator needs to run its own probes and its own canary
endpoints, described below.

The subnet owner sets hyperparameters and the target registry
policy. The owner does not score anyone. Scoring is mechanical
and identical for every validator running the reference code.

## Targets

A target is a public endpoint worth attesting: a subnet API, an
RPC node, a gateway URL. Each target has an identifier, a URL, a
method, an expected success condition (a status code class and,
where useful, a response fingerprint rule), and a difficulty
weight. Targets are public. The registry is published, so anyone
can see what is being probed and reproduce a probe by hand.

Canary targets are the exception, and they are the heart of the
mechanism. A canary is an endpoint the validator controls
completely. Its true state is known to the validator with
certainty because the validator sets it. Canaries are mixed into
the target list without being labelled as canaries. A canary can
be up, down, slow, or answering with a wrong body, and the
validator flips that state without warning. After the round, the
validator publishes which targets were canaries and what state
each was in, so any punishment can be audited after the fact.

## One round, step by step

A round runs inside one tempo. The sequence is fixed.

1. Assignment. The validator publishes the round: a round
   identifier, the list of targets for this round, and two
   deadlines, commit by and reveal by, expressed as block
   heights. The list mixes real targets with canaries. Miners do
   not know which is which. Each miner is assigned the full list
   in the prototype; at scale, miners are assigned overlapping
   subsets so every target is covered by many miners while no
   miner probes everything.

2. Probing. The miner fetches each target once, with a fixed
   timeout, and records an observation per target: status code
   (or a transport error class such as timeout, DNS failure or
   connection refused), latency in milliseconds, a fingerprint
   of the response body (a hash of a normalised prefix, never the
   body itself), and the time of the probe.

3. Commit. Before the commit deadline, the miner sends the
   validator a commitment: the hash of its full observation set
   together with a random salt it keeps secret. The commitment
   proves the miner had its answers at commit time. It reveals
   nothing about the answers.

4. Reveal. After the commit deadline and before the reveal
   deadline, the miner sends the observation set and the salt.
   The validator checks the hash matches the commitment. A reveal
   that does not match its commitment scores zero for the round.
   A miner that commits and never reveals scores zero. There is
   no partial credit for a late reveal, because a late reveal is
   exactly how copying would work.

5. Verification. The validator checks revealed observations
   against three sources of ground truth, detailed in the next
   section.

6. Scoring and weights. The validator turns each miner's round
   score into a weight, combines it with the miner's recent
   history, and sets weights on chain. Weights are the payment
   instruction. Honest, accurate miners earn. Everyone else
   earns proportionally less, down to zero.

## How validators score, mechanically

Three checks. All three are arithmetic. None involves judgement.

### Check one: canary truth

For every canary target, the validator knows the true state with
certainty. A miner whose observation matches the canary's true
state earns the canary's difficulty weight. A miner whose
observation contradicts it, for example reporting a down canary
as up, earns nothing for that target and takes a penalty
multiplier on the whole round. The penalty is deliberately
asymmetric: one proven lie costs more than one honest miss,
because a miss can be a network blip and a canary contradiction
cannot. The miner either probed and saw the truth, or did not
probe and guessed. Guessing wrong on a canary is proof of not
probing, or of lying. Both should be expensive.

### Check two: agreement with re-probes

The validator re-probes a random sample of the real targets
itself, at round time, and compares each miner's observation
with its own. Status class must match. The response fingerprint
must match where the target is fingerprintable. Latency is
checked under check three. Agreement earns the target's
difficulty weight. Disagreement earns nothing for that target.

The sample is random and chosen after reveals close, so a miner
cannot know which targets will be checked and probe only those.
In the prototype the validator re-probes every real target,
because the target list is small. The sampling rule is what
scales; the scoring rule does not change.

Agreement is with the validator's own probe, not with the crowd
of miners. This matters. Scoring by crowd agreement would pay
miners for herding, and a colluding majority could redefine the
truth. Scoring against independent ground truth, canaries plus
re-probes, means the crowd cannot move the answer.

### Check three: latency honesty

Reported latency is checked against what is physically plausible.
A miner reporting a latency below the floor for that target,
derived from the validator's own timing distribution and a
generous margin, is claiming a measurement it cannot have made.
Impossible latency scores zero for that target. Latency inside
the plausible band earns a small bonus scaled by how close it
sits to the observed distribution, so miners are paid for real
measurements and not for plausible inventions. The bonus is
small on purpose: latency is evidence of probing, not the
commodity itself, and paying heavily for speed would reward
miners for sitting next to the target rather than for telling
the truth about it.

### The round score

For miner m in one round:

    raw(m) = sum over targets t of difficulty(t) * correct(m, t)
             + latency_bonus(m)

where correct(m, t) is 1 when the observation matches ground
truth and 0 otherwise, and the latency bonus is capped at ten
percent of the maximum raw score.

    round_score(m) = raw(m) / max_possible
                     * canary_penalty(m)

where canary_penalty(m) is 1 with no canary contradiction, and
multiplies by 0.25 for each canary contradiction, floored at
zero after three. A miner that contradicts three canaries in one
round scores zero for the round however accurate the rest looks,
because at that point the accurate parts are luck or copying.

### From scores to weights

Weights follow an exponential moving average of round scores, so
one bad round hurts and a pattern of bad rounds ends a miner's
income, while one lucky round does not make a liar rich:

    ema(m) = 0.7 * ema(m) + 0.3 * round_score(m)

The validator sets weights proportional to ema across registered
miners, normalised to sum to one, subject to the subnet's
hyperparameters (maximum weight clip, minimum weight count). A
miner with ema at zero gets weight zero. Weight setting uses the
subnet's commit-reveal weights path when enabled, so validators
cannot copy each other's weights either. The same anti-copying
discipline applies to referees as to players.

## Gaming analysis

Each attack we can think of, and the mechanical counter. If an
attack has no counter, we say so.

Copying another miner's answers. Countered by commit then
reveal. Commitments close before any reveal is visible, so there
is nothing to copy at commit time, and a reveal that does not
match its earlier commitment scores zero. Copying the validator
is countered the same way: re-probe results are not published
until after reveals close.

Lazy reporting: always answering "up" without probing. Most
targets are up most of the time, so this looks accurate until it
matters. Countered by canaries. A down canary reported as up is
a proven non-probe, and the penalty multiplier makes a round of
lazy answers worth a fraction of an honest round. Canary states
flip without warning, so "always up" and "always down" both get
caught, and a miner cannot learn a safe fixed answer.

Probing only the easy targets. Countered by difficulty weights.
Targets that are flaky, slow or frequently down carry more
weight, and canaries carry the most. Skipping hard targets caps
a miner's score well below an honest miner's.

Detecting canaries and behaving only for them. This is the
serious attack, so the defences are layered. Canary endpoints
are ordinary HTTPS endpoints with ordinary names, rotated
regularly, served from the same kind of infrastructure as real
targets. Their state flips are randomised in timing and kind:
down, slow, wrong body, wrong status. A miner that probes
honestly cannot tell a canary from a real target, and does not
need to. A miner trying to detect canaries must spend effort
fingerprinting endpoints instead of probing them, and every
rotation resets that work. Honest limit: a determined miner with
a long memory could build a list of suspected canaries over
weeks. Rotation plus fresh canary pools per validator is the
counter, and it raises the cost of the attack above the cost of
honesty, which is the standard a mechanism has to meet. It does
not make the attack impossible, and we do not claim it does.

Collusion: miners agreeing on answers. Countered by scoring
against ground truth rather than the crowd. A colluding group
that agrees on a wrong answer scores zero together. A colluding
group that agrees on the right answer had to probe to know it,
at which point collusion bought them nothing. The one thing
collusion could still buy is coordinated canary detection, which
is the attack above with more hands. Rotation is the counter
there too.

Sybil identities: one operator running many miners. Registration
burn makes each identity cost something, and the mechanism pays
for independent vantage points. Ten miners on one connection
report near-identical latencies and identical failures, which
the latency distribution check can see: their observations are
correlated in a way genuinely independent miners are not. The
prototype records this correlation and the scoreboard shows it.
Weight discounting for correlated clusters is on the roadmap,
stated plainly as not yet implemented. Honest limit: Sybil
resistance here is economic and statistical, not absolute. That
is true of every subnet, and pretending otherwise would be the
kind of claim this project exists to punish.

Latency fabrication: inventing plausible numbers. Countered by
the plausibility floor and the distribution bonus. A fabricated
latency must land inside a band the miner cannot observe in
advance, round after round, for every target. Real measurement
is cheaper.

Replay: resubmitting last round's observations. Countered by
round identifiers inside the commitment and by canary flips. Last
round's truth is this round's canary contradiction.

Validator gaming: a validator favouring its own miners, or
copying another validator's weights. Weight copying is countered
by commit-reveal weights. Favouritism is countered by
transparency: canary states and flip history are published after
each round, re-probe results are published, and the scoring code
is open, so any miner can recompute its own score and prove a
validator scored it wrongly. On testnet with one validator this
is a promise backed by published data. On mainnet with many
validators, Yuma consensus does the rest. We state the testnet
limit plainly rather than dressing it up.

Griefing targets: probing so aggressively that miners harm the
endpoints they attest. Countered by protocol: one probe per
target per round, fixed timeout, no retries inside a round, and
a target registry policy that only lists endpoints whose owners
want attestation or that are public infrastructure built for
load. Witness must never become a denial of service with a
token attached.

## Why this needs Bittensor

A centralised prober is one vantage point and one throat to
choke. Its operator can be wrong, captured, or quietly paid to
say a dead subnet is alive, and nobody can tell. Witness
replaces trust in an operator with payment for provable honesty:
many independent miners, sealed reports, secret ground truth,
mechanical scoring, public punishment. Distributed competition
is not decoration here. It is the only way the commodity, proof
of reachability from many places at once, can exist at all. And
the incentive design is the product: anyone can probe an
endpoint, but paying strangers to probe honestly, and catching
the ones who do not, is the hard part Bittensor exists to solve.

## Economics beyond emissions

Emissions bootstrap the miner set. The sustainable model is
attestation fees: subnet owners and gateway operators pay for
targets to be watched, per target per tempo, because provable
uptime is worth money to anyone selling reliability or claiming
emissions. Consumers such as routers pay for the attested feed,
or stake to read it. The prototype does not implement fees. It
implements the mechanism fees would pay for, and the roadmap
says so in that order.

## Honest limitations of the prototype

- One validator, ours, on testnet. Scoring transparency is
  published data plus open code, not yet many-validator
  consensus.
- Our own miners, labelled as ours, including one deliberate
  liar run to prove punishment. No fake third parties, ever.
- The target list is small and hand picked. Registry governance
  is a policy document, not a contract, at this stage.
- Sybil cluster discounting is measured and displayed, not yet
  applied to weights.
- Fees are designed, not implemented.
- The scoreboard shows what the validator saw. Block height and
  tempo are printed on it so freshness can be checked against
  the chain.

## What done looks like

A live subnet on Bittensor testnet with a NetUID anyone can look
up. Miners probing real targets and canaries every round.
Commitments before reveals, every time. A liar miner caught by a
canary and cut to zero weight on chain, with the transaction
shown. A public scoreboard whose block height matches the chain.
A README whose scoring formula matches the validator code, line
for line in intent. And Subnet Router reading Witness
attestations to decide where traffic goes, because the first
customer should be real.
