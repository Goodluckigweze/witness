#!/usr/bin/env bash
# Witness daily rounds: one deterministic command.
# Runs 3 rounds on Bittensor testnet NetUID 701, verifies the
# evidence landed, publishes state in one commit.
# Prints one RESULT line. Exit 0 only when everything verified.
set -euo pipefail
cd "$(dirname "$0")"

BEFORE=$(venv/bin/python -c "import json;print(len(json.load(open('state.json'))['rounds']))")

venv/bin/python scripts/run_round.py --rounds 3 --set-weights

cp state.json scoreboard_state.json

venv/bin/python - "$BEFORE" <<'PYEOF'
import json, sys
from datetime import datetime, timezone
before = int(sys.argv[1])
d = json.load(open("state.json"))
rounds = d["rounds"]
assert len(rounds) == before + 3, f"rounds {before} -> {len(rounds)}"
today = datetime.now(timezone.utc).date().isoformat()
assert d["updated_at"].startswith(today), d["updated_at"]
w = rounds[-1]["weights"]
assert w["liar"] < w["miner1"] and w["liar"] < w["miner2"], w
print(f"VERIFY ok rounds={len(rounds)} liar={w['liar']:.4f} "
      f"honest={w['miner1']:.4f} updated={d['updated_at']}")
PYEOF

git add state.json scoreboard_state.json
if git diff --cached --quiet; then
  echo "RESULT ok no-change rounds=$BEFORE"
  exit 0
fi
git commit -q -m "Daily rounds: liar caught, weights set on NetUID 701"
git push -q
echo "RESULT ok published commit=$(git rev-parse --short HEAD)"
