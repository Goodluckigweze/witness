# Track 1 Build a Subnet: scoping memo

Prepared 10 December 2026 for Goodluck Igweze. Research only.
Nothing registered, created or spent.

## The headline correction

Track 1 is not a $6,000 track. The HackQuest event page puts the
total pool at $17,000 and secondary coverage of the organiser
announcement splits it as Build a Subnet $11,000, Developer Tools
and Infrastructure $3,000, Build with Bittensor Subnets $3,000.
The reported Track 1 split is $7,000 first, $2,000 second, $1,000
third, plus ten community vote prizes of $100. The split itself is
not printed on the event page text we could read, so treat the
$11,000 total as well supported and the exact split as ASSUMED
until the Judging or Prizes tab is read signed in.

There is also a prize beyond cash. The event page states verbatim:
"The top three teams in the Build a Subnet track will receive
fast-track consideration for incubation with Bitstarter, one of
Bittensor's leading subnet incubators and launchpads." Full
incubation is subject to Bitstarter assessment. For a solo builder
with no mainnet TAO, that consultation and launch path is worth
more than the difference between second and third place, and it
means the pitch must read like a subnet that could actually launch,
not a hackathon toy.

## 1. What Track 1 actually requires

Verified on the HackQuest event page
(https://www.hackquest.io/hackathons/2026-Bittensor-Global-Hackathon),
read 10 December 2026.

Dates: 27 November to 12 January 2027, all schedules UTC+8.
Rosters lock 12 January 2027, 11:59PM UTC+8, which is 16:59 WAT.
Note the conflict with our earlier record of 09:59 WAT. The page
says 11:59PM UTC+8. 23:59 UTC+8 is 15:59 UTC, which is 16:59 WAT.
ASSUMED: the submission form may close earlier than the roster
lock. What settles it: read the countdown on the signed in event
page. Plan to submit by 11 January regardless.

Submission requirements, verbatim from the page:

- Project Overview and Track Selection: "Project name, concise
  description, and selected track"
- GitHub Repository and Working Prototype: "Open-source repository
  with clear setup instructions and technical documentation" and
  "Functional prototype or proof of concept (PoC)"
- Demo Video: "Demo video or live product walkthrough showcasing
  core functionality."
- Testnet Deployment (Only Track 1): "Deploy a live subnet on
  Bittensor Testnet and provide your Testnet NetUID."
- Short Pitch: "Brief pitch deck or written summary explaining
  go-to-market strategy."

So yes, testnet registration is mandatory and a NetUID must be
provided on the form. A local chain subnet does not satisfy the
letter of the requirement.

Participation rules, verbatim where it matters:

- "Eligibility: Open worldwide to builders aged 18+, subject to
  local laws and sanctions."
- "Team Size: 1-5 members per team. Each participant may join only
  one team and submit one project."
- "Pre-Existing Projects: Allowed only with clear disclosure in
  your README and submission form. Judges will evaluate only new
  code, features, or subnet/testnet work built during the
  hackathon."
- "Prize Payouts: Distributed via on-chain USDC transfer within
  30 days of the winner announcement, subject to standard
  KYC/sanctions verification."

Two flags in that list. First, "submit one project" sits awkwardly
against our three entries across three tracks. The form itself
allowed Miner Pay Scanner and Subnet Router under one account, so
the working reading is one project per track, but that is ASSUMED.
What settles it: the signed in submission page behaviour when a
third project is created, or a direct question to the organisers.
Second, payout is KYC gated. That is payout stage only, which our
rules accept, and the identity step would be Goodluck's at that
point.

### Judging criteria, verbatim

From the event page, with the page's own note: "The criteria
listed above are the overall judging criteria. Please check the
Judging page to see the specific criteria for each track." The
per track Judging page was not readable signed out, so track
specific weights are ASSUMED to match these until checked.

- Market relevance and commercial potential (15%): "Usefulness of
  the subnet's commodity, demonstrated market need, addressable
  market, and differentiation from existing solutions."
- Incentive mechanism design (30%): "Soundness, economic
  efficiency, and robustness of the incentive mechanism against
  gaming, collusion, and adversarial behavior."
- Suitability for Bittensor (10%): "Compelling rationale for using
  Bittensor, demonstrating how distributed competition and
  incentive mechanisms can produce a superior or more
  cost-effective commodity."
- Technical execution (25%): "Functionality, quality, and
  completeness of the working testnet implementation, and
  consistency between the proposed mechanism and the deployed
  prototype."
- Scalability and economic sustainability (10%): "Ability to scale
  production, attract and retain competitive miners, and develop a
  sustainable economic model beyond reliance on emissions alone."
- Go-to-market strategy (10%): "Credibility of the proposed
  commercialization strategy, identification of target customers,
  customer acquisition channels, monetization model, and roadmap
  towards mainnet deployment."

Read the weights plainly. Mechanism design plus technical
execution is 55 percent of the score. The winning entry is the one
whose incentive mechanism is hardest to game on paper and whose
testnet prototype visibly does what the paper says. Market story
and go-to-market together are 25 percent, so a credible customer
and a mainnet roadmap matter, but they do not rescue a weak
mechanism.

The judges are named on the page: Bitstarter (Paul Bernheim),
General Tensor, Yuma Group, Dendrites (Subnet 114), Score
(Subnet 44) and Openroboto (Subnet 80). These are subnet operators
and investors. They will probe the mechanism for gaming and ask
who pays. Write for them.

### Stated use-case themes for Track 1, verbatim

- "Novel ML models and training: Coordinate distributed model
  training or inference while preventing low-quality gaming."
- "Decentralized storage and compute: Verify compute or storage
  availability and execution integrity without central trust."
- "Data collection and validation: Incentivize high-value dataset
  curation while filtering out duplicate or poisoned data."
- "Consensus and economic design: Build reward and scoring
  mechanisms that resist collusion, Sybil attacks, and
  weight-copying."
- "Cross-chain interoperability: Connect subnets with external
  blockchains securely without centralized bottlenecks."
- "Privacy and zero-knowledge: Run confidential inference or
  encrypted workloads without exposing user inputs or weights."
- "Real-world intelligence and predictions: Aggregate external
  signals and score forecasts accurately against delayed ground
  truth."

Every concept below is mapped to one of these themes by name,
because a judge scanning for fit should find it in the first
paragraph.

## 2. Testnet subnet registration today

Verified live against the testnet chain on 10 December 2026 using
btcli from the bittensor 11.3.8 package already in the router venv,
read-only queries only.

- Subnet registration cost on testnet right now: exactly
  1.0 test TAO. Command: btcli query subnet-registration-cost
  --network test.
- Our testnet wallet 5FZV6Ak6BEsyrR9w4NicWyHfeTkCFf2QpfwZcRjUjroiT9zy
  holds 4.0 test TAO, not the 1.0 we had recorded. Command:
  btcli query balance --network test --coldkey <address>.
- Neuron registration burn floor: min_burn reads 500000 rao,
  which is 0.0005 TAO, on a live testnet subnet's hyperparameters.
  A fresh subnet we own starts at or near that floor, so registering
  a handful of miner and validator hotkeys costs well under
  0.01 test TAO in burn, plus small transaction fees.
- Validator permit: on a subnet where the only stake is ours, a
  small self stake on the validator hotkey is enough to hold a
  permit and set weights. Budget 0.5 test TAO of stake to be safe.
  ASSUMED until proven on our own subnet; the exact minimum depends
  on the metagraph at the time.

Conclusion: 4.0 test TAO is comfortably enough. One registration
at 1.0, neurons and stake under 1.0, leaving roughly 2.0 in
reserve. The risk is not the balance, it is the price moving. The
registration cost doubles each time anyone registers a subnet, then
decays back over about two weeks, floored at the network minimum,
which on testnet currently reads 1.0. Hackathon season means other
teams will register. If the cost is spiked when we go, we wait for
decay or top up. Register early in the build, not at the end.

Faucet route if more is ever needed: there is no public web faucet
any more. Current routes are the Bittensor Discord testnet-faucet
channel (post the coldkey SS58, never the mnemonic) and a
third-party Taoswap faucet that sends a small fixed amount per day
without a wallet, more with a mainnet wallet signature. We have no
mainnet TAO, so the open claim or Discord are our routes. Neither
is needed at the current balance.

The steps, from official docs, in order:

1. Check the live cost first: btcli query subnet-registration-cost
   --network test --json.
2. Dry run: btcli tx register-subnet --dry-run with the owner
   wallet, network test.
3. Register: btcli tx register-subnet. The lock is not a refundable
   deposit; it becomes the subnet pool's initial TAO reserve. On
   testnet that is fine, the tokens are free.
4. Activate: a new subnet starts inactive. After the activation
   delay, btcli tx start-call --netuid <id> flips it on. Until then
   it earns nothing and epochs do not run.
5. Set hyperparameters: tempo, min and max burn, weights rate
   limit, commit reveal on. Commit reveal should be on from day
   one; it is part of the anti-gaming story.
6. Register miner and validator hotkeys on the netuid, stake the
   validator, publish axon endpoints, run the validator loop that
   queries miners and sets weights each tempo.

One operational warning. Codespaces free tier sleeps when idle.
A validator that sleeps misses tempos and weights go stale. The
demo does not need 24 hour uptime, but the subnet should look alive
when judges check during 12 to 20 January. Plan a keep-alive
pattern like the Fantasy Bags one, and say plainly in the README
what runs where.

## 3. Three concepts

All three reuse what we already have: the router's provider
probing and scoring, the Miner Pay pipeline's chain reads across
137 subnets, and the honest labelling pattern judges have already
seen in our other two entries. None needs mainnet TAO, paid APIs
or a GPU. Fortytwo credits expiring 4 January are not load bearing
in any of them.

### Concept A: Witness, an uptime attestation subnet

Theme fit: "Decentralized storage and compute: Verify compute or
storage availability and execution integrity without central
trust", with a strong secondary fit to consensus and economic
design.

The use case in one sentence: Witness pays independent miners to
prove, from many places at once, whether a subnet API is actually
up, so routers and subnet owners stop trusting self-reported
status pages.

What miners provide: signed probe observations. Each tempo the
validator assigns probe targets, which are public endpoints such as
subnet APIs, RPC nodes and gateway URLs. A miner fetches the
target, and commits a hash of the observation first (status code,
latency bucket, response fingerprint, timestamp), then reveals it.
Commit then reveal stops miners copying each other's answers.

How validators score, objectively: three checks, all mechanical.
First, agreement: the validator re-probes a random sample of the
same targets itself and scores miners whose revealed observation
matches ground truth. Second, canary targets: the validator
controls some endpoints whose true state it flips without telling
miners, including endpoints that are deliberately down or slow.
A miner reporting a canary as up when it was down is caught with
certainty, not by opinion. Third, latency honesty: reported
latency is checked against the validator's own timing distribution
for that target, and impossible claims score zero. Rewards follow
accuracy weighted by target difficulty, so probing only easy
targets earns little.

Why it is not a copycat: nearest neighbours are TAOstatus
(Subnet 104), bitts.io (Subnet 114, a judge's own subnet) and
off-chain registries that probe endpoints centrally. Those report
status. None of them, so far as public material shows, runs a
commit-reveal probe market where lying about a canary is
mechanically punished. The commodity is not a dashboard, it is
attested observations other software can consume. Our own Subnet
Router is the first customer: it already scores providers, and
Witness gives it independent evidence instead of its own probes.
That gives the go-to-market section a real first user, which is
rare in this field. ASSUMED: the internal mechanisms of Subnet 104
and 114 are not fully public; what settles it is reading their
repos before we write the differentiation paragraph.

Build effort: 8 to 11 working days. Miner and validator on the
Bittensor SDK, probe engine lifted from the router, canary server,
commit-reveal handling, weight setting, public scoreboard page.

Demo in one shot: kill a canary endpoint on screen, watch miners
report it down within one tempo, watch the one miner we deliberately
run as a liar get its weight cut to zero, then show the router
failing over using Witness data. One screen, cause and effect.

Honest win odds: top three perhaps 25 to 35 percent if the
mechanism write-up is tight and the testnet subnet is visibly
alive. First place perhaps 10 percent. The field will include
teams with more people and existing subnet code.

### Concept B: Forecast scoring subnet for macro events

Theme fit: "Real-world intelligence and predictions: Aggregate
external signals and score forecasts accurately against delayed
ground truth."

The use case in one sentence: miners submit probability forecasts
for scheduled macro events, and the subnet pays whoever was
calibrated best once the real number lands.

What miners provide: probability distributions over outcomes such
as a central bank decision, a CPI print bucket, or an FX pair
closing range, submitted before a deadline and committed on chain
by hash.

How validators score, objectively: Brier score against the
published outcome, which is mechanical and impossible to argue
with. Proper scoring rules reward honest probabilities, which is
the textbook answer to gaming. Sybil resistance comes from
registration burn plus the fact that splitting one forecast across
many identities does not improve expected Brier score.

Why it is not a copycat: it is, partly. Prediction is crowded:
Synth (Subnet 50), Almanac (Subnet 41), Numinous (Subnet 6),
MANTIS (Subnet 123) and Zeus (Subnet 18, weather) all live here.
A macro calendar angle is narrower, and Goodluck's FX work is a
genuine edge in writing the mechanism, but a judge will ask why
this is not Synth with a calendar. The demo is also weak inside
the window: ground truth arrives on the event schedule, not ours,
so the video shows submissions and a scoring replay rather than a
live result.

Build effort: 6 to 9 days. The scoring maths is easy; the event
calendar, outcome ingestion and dispute-free ground truth source
are the work.

Demo in one shot: a replay of a past BoJ or Fed decision where
miner forecasts are scored live on screen and weights move.

Honest win odds: top three perhaps 15 to 20 percent. Strong
mechanism marks, weak differentiation and demo marks.

### Concept C: Chain economics attestation subnet

Theme fit: "Data collection and validation" plus consensus and
economic design.

The use case in one sentence: miners compute subnet economics
snapshots from chain state, and validators verify them by
recomputing, so miner pay data becomes attested instead of
scraped.

What miners provide: per subnet figures such as burn fraction,
paid miner counts, median miner pay and registration burn, computed
for a named block height, committed by hash.

How validators score, objectively: exact recomputation. The
validator reads the same block, recomputes a random sample of
fields, and scores miners on exact match. This is the most
objective scoring of the three; there is no judgement anywhere.

Why it is not a copycat: nearest neighbours are analytics products
and explorers, which publish figures nobody attests. The Miner Pay
Scanner pipeline already computes exactly these fields across 137
subnets, so the prototype is mostly built. The weakness is the
market: who pays for attested miner pay data, and why does it need
a subnet rather than a signed API? The suitability for Bittensor
answer is thin, and judges from Yuma and Bitstarter will press it.

Build effort: 5 to 7 days, the fastest of the three.

Demo in one shot: a miner submits a snapshot with one figure
deliberately wrong, the validator recompute catches it, weight
goes to zero, the honest miners split the tempo.

Honest win odds: top three perhaps 10 to 15 percent. Excellent
technical execution marks, weak market and sustainability marks.

### Scoring the three against the judging criteria

Scores are our honest estimate out of the criterion weight,
assuming each is built to the same standard.

| Criterion (weight) | A: Witness | B: Forecast | C: Chain econ |
| --- | --- | --- | --- |
| Market relevance (15) | 12 | 9 | 7 |
| Incentive mechanism (30) | 25 | 24 | 26 |
| Suitability for Bittensor (10) | 9 | 7 | 5 |
| Technical execution (25) | 20 | 17 | 22 |
| Scalability and sustainability (10) | 8 | 6 | 5 |
| Go-to-market (10) | 8 | 6 | 5 |
| Total (100) | 82 | 69 | 70 |

Witness wins on the two things the rubric rewards most after the
mechanism itself: a commodity with named buyers (subnet owners,
routers, gateway operators) and a reason the work must be
distributed. Probing from one machine proves nothing about global
reachability; probing from fifty miners does. That sentence is
the suitability argument, and it is true.

## 4. Recommendation and plan

Build Concept A, Witness.

### Week by week to 12 January

Week of 14 December: mechanism spec written first, in the open,
before code. Register the testnet subnet early while the cost
reads 1.0, activate it, set hyperparameters, register our own
miner and validator hotkeys. Skeleton miner and validator talking
to each other on testnet. Dark Factory runs 14 to 21 December and
Codegeist closes 22 December, so this week is light by design:
spec, registration, skeleton.

Week of 21 December: probe engine from the router codebase,
commit-reveal observation flow, canary server, validator scoring
(agreement, canary, latency), weight setting each tempo. First
honest end to end tempo on testnet. Codegeist is done by the
22nd, so this is the main build week.

Week of 28 December: scoreboard page, liar miner for the demo,
router integration reading Witness attestations, tests, README
and mechanism document polished. Invite two or three friendly
miners from the community to register on the testnet subnet if
possible; a metagraph with only our own UIDs looks staged, and
saying so plainly is better than faking it.

Week of 4 January: freeze features. Fortytwo credits expire
4 January and nothing depends on them. Film the demo, write the
pitch, fill the HackQuest form in draft, keep the validator alive.

Week of 11 January: submit by 11 January, a full day early.
Keep-alive through judging to 20 January, with the scoreboard
showing live tempos.

### Risks

- Registration cost spikes before we register. Mitigation:
  register in week one, and the balance covers a doubling to 2.0.
- Codespace sleep makes the validator look dead during judging.
  Mitigation: keep-alive checks like Fantasy Bags, honest uptime
  note in the README.
- Only our own miners on the metagraph. Mitigation: label them,
  run miners with genuinely different behaviour including the
  liar, and invite community miners. Never fake third parties.
- The one project rule reading. Mitigation: ask the organisers or
  watch the form behaviour when creating the third project; if it
  blocks, that decision comes back to Goodluck immediately.
- Scope creep into a general oracle. Mitigation: probe attestation
  only, one commodity, done well.

### Exact first three steps

1. Goodluck approves the concept and the name. Nothing is
   registered before that word.
2. Write the mechanism spec as the first file in the repo, before
   code: commodity, commit-reveal flow, canary design, scoring
   formula, gaming analysis. This document is 30 percent of the
   score wearing a README's clothes.
3. Register the testnet subnet the same day the spec lands, while
   the cost reads 1.0 test TAO, then activate and set
   hyperparameters with commit reveal on.

## 5. Professional polish plan for Witness

The standard: a judge giving this five minutes should find a live
subnet, a mechanism they cannot easily game, and a product that
looks maintained by someone serious. No vibe-coded look, plain
human punctuation, no decorative dashes anywhere judge-facing.

### Repo presentation

- Repo name plain and searchable, description one sentence, topics
  set. Licence file present. No generated filler commits.
- First screen of the README answers four questions in order: what
  commodity, why distributed, how lying is caught, where is it
  live. NetUID, testnet explorer link and scoreboard link above
  the fold.
- README structure: the problem in three sentences; the mechanism
  with the scoring formula written out; the gaming analysis naming
  each attack and the defence; architecture diagram as a simple
  table or plain ASCII, not a decorative image; run a miner in
  five commands; run a validator; honest limitations section in
  the same style as our other entries; roadmap to mainnet with the
  registration cost reality stated; disclosure of pre-existing
  code reused from Subnet Router, as the rules require.
- Tests visible and green, with the scoring tests named so a judge
  can read the mechanism in the test names.

### Live demo page quality bar

- One page, fast, no build step, same discipline as the router
  page. Real data only, with the block height and tempo shown so
  freshness is provable at a glance. Auto refresh.
- Shows: targets being probed, last tempo results per miner,
  canary status labelled as canary, weights as set on chain, and
  the liar miner's punishment history. Anything simulated is
  labelled simulated, in the open, as always.
- Typography plain and readable on a phone, because at least one
  judge will open it on one.

### Demo video shot list

Target three minutes, voiceover throughout, subtitles burned in.

1. The problem in one shot: a subnet status page saying up while
   the API is down. Name the cost of trusting it.
2. The live scoreboard: real netuid, real tempo, miners probing.
3. Kill the canary on screen. Miners report it down. The liar
   miner reports it up.
4. Weights move on chain. The liar goes to zero. Show the
   transaction, not a mock.
5. The router consuming Witness data and failing over.
6. Close on the mechanism sentence and the mainnet roadmap.

### What a judge verifying in five minutes must be able to check

- The NetUID resolves on a testnet explorer and the subnet is
  active, with recent weight setting transactions.
- The scoreboard's block height matches the chain within a tempo.
- The README scoring formula matches the validator code, by
  reading one named function.
- A miner can be registered and run from the README alone, in
  five commands, on a clean machine.
- The canary mechanism is real: the canary endpoints are listed
  after the fact and their flip history is published, so the
  punishment in the demo can be audited.
- Limitations are stated before the judge finds them.

## Open ASSUMED items

- Exact Track 1 prize split. Settles by: signed in Prizes or
  Judging tab.
- Per track judging weights. Settles by: signed in Judging page.
- Submission close time, 09:59 versus 16:59 WAT on 12 January.
  Settles by: signed in countdown. We submit 11 January either way.
- One project rule meaning one per track. Settles by: form
  behaviour or organiser answer.
- Internal mechanisms of Subnet 104 and 114 for the
  differentiation paragraph. Settles by: reading their public
  repos during the build.
- Validator permit stake needed on our own subnet. Settles by:
  doing it in week one.
