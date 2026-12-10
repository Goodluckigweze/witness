# Witness demo script

Target three minutes. Voiceover throughout, subtitles burned in.
Every claim on screen must match what the screen shows. Honest
claims only: our miners, our validator, testnet, labelled.

## Shot 1: the problem (0:00 to 0:30)

Screen: a subnet status page saying up, beside the same service
API failing. Then the Witness title.

Voiceover: "Every subnet publishes its own status page. That is
the seller grading its own homework. When a subnet API dies, the
status page keeps saying fine, and every app built on it breaks
with no warning. Witness fixes that with paid independent
checkers."

## Shot 2: the live subnet (0:30 to 1:00)

Screen: scoreboard with NetUID 701, block height ticking,
targets listed, miners probing. Cut to the testnet explorer
showing NetUID 701 active.

Voiceover: "This is Witness, live on Bittensor testnet, NetUID
701. Miners probe real endpoints every round. They commit a
sealed hash of what they saw before anyone reveals, so nobody
can copy. The block height on this page matches the chain.
Check it yourself."

## Shot 3: kill the canary (1:00 to 1:40)

Screen: canary endpoint up. Flip it down on screen. Round runs.
Honest miners report down. The liar miner, labelled on screen as
our deliberate liar, reports up.

Voiceover: "Hidden in the target list are canaries, endpoints
the validator controls and flips without warning. Watch. The
canary goes down. Honest miners report it down. Our deliberate
liar, who never probes and always says up, reports it up. That
is not an opinion. That is proof."

## Shot 4: punishment on chain (1:40 to 2:15)

Screen: round scores, liar score crushed by the penalty
multiplier, weights set, extrinsic shown, explorer page for the
transaction.

Voiceover: "One proven lie costs more than one honest miss. The
liar's score is cut by the penalty multiplier and its weight
goes to near zero, set on chain in this transaction. After the
round, the canary and its flip history are published, so anyone
can audit the punishment."

## Shot 5: the first customer (2:15 to 2:45)

Screen: Subnet Router scoreboard, then Witness attestation
feeding a routing decision, traffic failing over from a down
provider.

Voiceover: "Our first customer already exists. Subnet Router,
our Developer Tools entry in this hackathon, routes traffic
between subnet providers. Witness gives it independent proof of
which providers are alive, instead of trusting their status
pages. We built the customer first, then the trust layer it was
missing."

## Shot 6: close (2:45 to 3:00)

Screen: mechanism sentence, repo, NetUID, roadmap line.

Voiceover: "Witness pays strangers to tell the truth about
uptime, and catches the ones who do not, mechanically. Testnet
today, attestation fees and mainnet next. The mechanism is in
the repo, written before the code. Try to game it."
