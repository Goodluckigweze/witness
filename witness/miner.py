"""The miner. Receives a round assignment, probes every target
once, commits a hash of its observations, then reveals them when
asked. The reveal must match the commitment or the round is zero.

Two behaviours ship in this repo. HonestMiner really probes.
LiarMiner never probes and always reports up with an invented
latency. The liar exists to prove punishment works, is labelled
as a liar everywhere it appears, and is run by us on purpose.
"""
import time

from fastapi import FastAPI
from pydantic import BaseModel

from .probe import probe_all
from .protocol import (Observation, RoundAssignment, fingerprint_body,
                       make_commitment)


class HonestMiner:
    behaviour = "honest"

    def __init__(self, miner_id):
        self.miner_id = miner_id
        self._pending = {}  # round_id -> (observations, salt)

    def observe(self, assignment: RoundAssignment):
        return probe_all(assignment.targets)

    def commit(self, assignment: RoundAssignment) -> str:
        observations = self.observe(assignment)
        commitment, salt = make_commitment(observations)
        self._pending[assignment.round_id] = (observations, salt)
        return commitment

    def reveal(self, round_id: str):
        observations, salt = self._pending.pop(round_id)
        return observations, salt


class LiarMiner(HonestMiner):
    """Reports every target up without probing. The canary catches
    this with certainty the first time a canary is down."""
    behaviour = "liar"

    def observe(self, assignment: RoundAssignment):
        now = time.time()
        return [
            Observation(
                target_id=t.target_id,
                status_code=200,
                error_class="",
                latency_ms=42.0,
                fingerprint=fingerprint_body(b"witness canary ok\n"),
                probed_at=now,
            )
            for t in assignment.targets
        ]


class AssignmentIn(BaseModel):
    round_id: str
    targets: list
    commit_deadline_block: int = 0
    reveal_deadline_block: int = 0


class RevealIn(BaseModel):
    round_id: str


def make_miner_app(miner: HonestMiner) -> FastAPI:
    app = FastAPI(title=f"Witness miner {miner.miner_id}")

    @app.get("/health")
    def health():
        return {"miner_id": miner.miner_id, "behaviour": miner.behaviour,
                "status": "up"}

    @app.post("/commit")
    def commit(body: AssignmentIn):
        assignment = RoundAssignment.from_dict(body.model_dump())
        commitment = miner.commit(assignment)
        return {"miner_id": miner.miner_id, "round_id": body.round_id,
                "commitment": commitment}

    @app.post("/reveal")
    def reveal(body: RevealIn):
        observations, salt = miner.reveal(body.round_id)
        return {"miner_id": miner.miner_id, "round_id": body.round_id,
                "observations": [o.to_dict() for o in observations],
                "salt": salt}

    return app
