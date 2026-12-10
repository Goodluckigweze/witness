#!/usr/bin/env bash
# Codespaces start hook for the Witness scoreboard.
# Sets up the venv from the README quick start, then starts the
# scoreboard fully detached so it stays up on port 8091.
# The scoreboard is read only. It serves the recorded rounds and
# reads the current testnet block height. No wallet is loaded.
# Everything is logged to codespace-start.log in the workspace
# root. Server output goes to scoreboard-server.log.
set -u
cd /workspaces/witness || exit 1
LOG=/workspaces/witness/codespace-start.log
SRVLOG=/workspaces/witness/scoreboard-server.log
{
  echo "=== start $(date -u +%FT%TZ) ==="
  python3 --version
  if [ ! -x venv/bin/uvicorn ]; then
    python3 -m venv venv || echo "venv creation failed"
    ./venv/bin/pip install --upgrade pip
  fi
  ./venv/bin/pip install -r requirements.txt
  echo "pip install exit: $?"
  if pgrep -f "uvicorn witness.scoreboard:app" >/dev/null 2>&1; then
    echo "scoreboard already running"
  else
    setsid nohup ./venv/bin/uvicorn witness.scoreboard:app --host 0.0.0.0 --port 8091 > "$SRVLOG" 2>&1 < /dev/null &
    echo "scoreboard launched, pid $!"
  fi
  for i in $(seq 1 24); do
    if curl -s -o /dev/null --max-time 3 http://localhost:8091/api/state; then
      echo "scoreboard answering on 8091 after ${i} tries"
      break
    fi
    if ! pgrep -f "uvicorn witness.scoreboard:app" >/dev/null 2>&1; then
      echo "scoreboard process died, relaunching once"
      setsid nohup ./venv/bin/uvicorn witness.scoreboard:app --host 0.0.0.0 --port 8091 > "$SRVLOG" 2>&1 < /dev/null &
    fi
    sleep 5
  done
  curl -s --max-time 3 http://localhost:8091/api/state > /dev/null && echo "final check: up" || echo "final check: NOT answering"
  echo "=== done $(date -u +%FT%TZ) ==="
} >> "$LOG" 2>&1
