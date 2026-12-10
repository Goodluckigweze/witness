"""The validator. Assigns targets, collects commitments before
reveals, verifies against canary truth and its own re-probes,
scores mechanically, and turns scores into weights.

The round order is the security property: every commitment is
collected before any reveal is requested, so there is nothing to
copy. The code enforces that order rather than trusting it.
"""
import time
import uuid

import httpx

from .probe import probe_target
from .protocol import Observation, RoundAssignment, verify_commitment
from .scoring import GroundTruth, score_miner, update_ema, weights_from_ema


class Validator:
    def __init__(self, targets, canaries):
        """targets: real Target list. canaries: dict target_id ->
        (Target, Canary). Canaries join the assignment unlabelled."""
        self.targets = targets
        self.canaries = canaries
        self.ema = {}
        self.history = []

    def assignment_targets(self):
        mixed = list(self.targets) + [t for t, _ in self.canaries.values()]
        # Stable interleave so canaries are not always last.
        mixed.sort(key=lambda t: hash(t.target_id) % 997)
        return mixed

    def ground_truth(self, assignment):
        truths = {}
        for target in assignment.targets:
            if target.target_id in self.canaries:
                _, canary = self.canaries[target.target_id]
                # Truth comes from the canary state the validator
                # set. Latency baseline comes from probing it, so
                # the honesty floor is measured, not invented.
                own = probe_target(target)
                truths[target.target_id] = GroundTruth(
                    target_id=target.target_id,
                    is_up=canary.is_up,
                    is_canary=True,
                    fingerprint=canary.expected_fingerprint(),
                    validator_latency_ms=own.latency_ms,
                )
            else:
                own = probe_target(target)
                truths[target.target_id] = GroundTruth(
                    target_id=target.target_id,
                    is_up=own.is_up,
                    is_canary=False,
                    fingerprint=(own.fingerprint
                                 if own.is_up
                                 and target.fingerprint_rule == "exact"
                                 else ""),
                    validator_latency_ms=own.latency_ms,
                )
        return truths

    def run_round(self, miner_endpoints, block_height=0, client=None):
        """One full round against miner HTTP endpoints.

        miner_endpoints: dict miner_id -> base_url.
        Returns a round record dict, also appended to history.
        """
        own_client = client is None
        client = client or httpx.Client(timeout=30.0, trust_env=False)
        round_id = f"round-{uuid.uuid4().hex[:8]}"
        assignment = RoundAssignment(
            round_id=round_id,
            targets=self.assignment_targets(),
        )
        record = {
            "round_id": round_id,
            "started_at": time.time(),
            "block_height": block_height,
            "targets": [t.public_dict() for t in assignment.targets],
            "canary_ids": sorted(self.canaries.keys()),
            "miners": {},
        }
        try:
            # Phase 1: commitments. No reveals exist yet to copy.
            commitments = {}
            for miner_id, base in miner_endpoints.items():
                try:
                    resp = client.post(f"{base}/commit",
                                       json=assignment.to_dict())
                    resp.raise_for_status()
                    commitments[miner_id] = resp.json()["commitment"]
                except Exception as exc:
                    record["miners"][miner_id] = {
                        "verdict": "commit_failed", "error": str(exc),
                        "round_score": 0.0}
            # Phase 2: reveals, checked against commitments.
            reveals = {}
            for miner_id, base in miner_endpoints.items():
                if miner_id not in commitments:
                    continue
                try:
                    resp = client.post(f"{base}/reveal",
                                       json={"round_id": round_id})
                    resp.raise_for_status()
                    body = resp.json()
                    observations = [Observation.from_dict(o)
                                    for o in body["observations"]]
                    if verify_commitment(commitments[miner_id],
                                         observations, body["salt"]):
                        reveals[miner_id] = observations
                    else:
                        record["miners"][miner_id] = {
                            "verdict": "commitment_mismatch",
                            "round_score": 0.0}
                except Exception as exc:
                    record["miners"][miner_id] = {
                        "verdict": "reveal_failed", "error": str(exc),
                        "round_score": 0.0}
            # Phase 3: ground truth and mechanical scoring.
            truths = self.ground_truth(assignment)
            record["truths"] = {
                tid: {"is_up": t.is_up, "is_canary": t.is_canary}
                for tid, t in truths.items()}
            for miner_id, observations in reveals.items():
                result = score_miner(miner_id, observations,
                                     assignment.targets, truths)
                record["miners"][miner_id] = {
                    "verdict": "scored",
                    "round_score": round(result.round_score, 6),
                    "correct": result.correct,
                    "checked": result.checked,
                    "canary_lies": result.canary_lies,
                    "detail": result.detail,
                    "observations": [o.to_dict() for o in observations],
                }
            # Phase 4: EMA and weights.
            for miner_id in miner_endpoints:
                score = record["miners"].get(miner_id, {}).get(
                    "round_score", 0.0)
                self.ema[miner_id] = update_ema(
                    self.ema.get(miner_id, 0.0), score)
                record["miners"].setdefault(miner_id, {})
                record["miners"][miner_id]["ema"] = round(
                    self.ema[miner_id], 6)
            record["weights"] = {
                m: round(w, 6)
                for m, w in weights_from_ema(self.ema).items()}
            record["finished_at"] = time.time()
            self.history.append(record)
            return record
        finally:
            if own_client:
                client.close()
