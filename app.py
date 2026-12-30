"""Vercel entrypoint. Serves the committed scoreboard snapshot.

Rounds run outside Vercel on a schedule and commit fresh state.
The scoreboard reads that snapshot on each request.
"""
from witness.scoreboard import app

__all__ = ["app"]
