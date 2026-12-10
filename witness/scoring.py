"""Validator scoring. This file implements SPEC.md exactly.

Three mechanical checks: canary truth, agreement with validator
re-probes, latency honesty. One proven lie costs more than one
honest miss, because a miss can be a network blip and a canary
contradiction cannot.
"""
from dataclasses import dataclass, field

CANARY_PENALTY_PER_LIE = 0.25
CANARY_LIES_FOR_ZERO = 3
LATENCY_BONUS_CAP = 0.10
EMA_ALPHA = 0.3
# A reported latency below this fraction of the validator's own
# measured latency for the same target is physically implausible
# for a miner that really fetched it. Generous on purpose: miners
# near the target are legitimately faster than the validator.
LATENCY_FLOOR_FRACTION = 0.2
LATENCY_FLOOR_MS = 1.0


@dataclass
class GroundTruth:
    """What the validator knows for certain about one target."""
    target_id: str
    is_up: bool
    is_canary: bool = False
    fingerprint: str = ""       # expected fingerprint, "" = unchecked
    validator_latency_ms: float = 0.0


@dataclass
class MinerRoundResult:
    miner_id: str
    raw: float = 0.0
    max_possible: float = 0.0
    round_score: float = 0.0
    canary_lies: int = 0
    correct: int = 0
    checked: int = 0
    detail: list = field(default_factory=list)


def observation_correct(observation, truth: GroundTruth) -> bool:
    if observation.is_up != truth.is_up:
        return False
    if truth.fingerprint and observation.is_up:
        return observation.fingerprint == truth.fingerprint
    return True


def latency_plausible(observation, truth: GroundTruth) -> bool:
    if not observation.is_up:
        return True  # latency of a failure is not scored
    floor = max(LATENCY_FLOOR_MS,
                truth.validator_latency_ms * LATENCY_FLOOR_FRACTION)
    return observation.latency_ms >= floor


def latency_bonus(observation, truth: GroundTruth) -> float:
    """Small bonus for a measured-looking latency. Capped in total."""
    if not observation.is_up or truth.validator_latency_ms <= 0:
        return 0.0
    ratio = observation.latency_ms / truth.validator_latency_ms
    if ratio < LATENCY_FLOOR_FRACTION or ratio > 20.0:
        return 0.0
    # Full bonus inside a wide honest band, tapering outside it.
    if 0.5 <= ratio <= 4.0:
        return 1.0
    return 0.5


def score_miner(miner_id, observations, targets, truths) -> MinerRoundResult:
    """Score one miner's revealed observations for one round.

    targets: list of Target. truths: dict target_id -> GroundTruth.
    A target with no ground truth is not scored for anyone.
    """
    result = MinerRoundResult(miner_id=miner_id)
    by_id = {o.target_id: o for o in observations}
    bonus_units = 0.0
    bonus_possible = 0.0
    for target in targets:
        truth = truths.get(target.target_id)
        if truth is None:
            continue
        result.checked += 1
        result.max_possible += target.difficulty
        observation = by_id.get(target.target_id)
        if observation is None:
            result.detail.append({
                "target_id": target.target_id, "verdict": "missing",
                "is_canary": truth.is_canary})
            if truth.is_canary:
                result.canary_lies += 1
            continue
        correct = observation_correct(observation, truth)
        plausible = latency_plausible(observation, truth)
        if correct and not plausible:
            correct = False
            verdict = "impossible_latency"
        elif correct:
            verdict = "correct"
        elif truth.is_canary:
            verdict = "canary_lie"
            result.canary_lies += 1
        else:
            verdict = "wrong"
        if correct:
            result.correct += 1
            result.raw += target.difficulty
            bonus_units += latency_bonus(observation, truth)
            bonus_possible += 1.0
        result.detail.append({
            "target_id": target.target_id, "verdict": verdict,
            "is_canary": truth.is_canary,
            "reported_up": observation.is_up, "true_up": truth.is_up,
            "reported_latency_ms": observation.latency_ms})
    if result.max_possible <= 0:
        result.round_score = 0.0
        return result
    bonus = 0.0
    if bonus_possible > 0:
        bonus = (LATENCY_BONUS_CAP * result.max_possible
                 * bonus_units / bonus_possible)
    result.raw += bonus
    normalised = min(1.0, result.raw / (result.max_possible
                                         * (1.0 + LATENCY_BONUS_CAP)))
    if result.canary_lies >= CANARY_LIES_FOR_ZERO:
        penalty = 0.0
    else:
        penalty = CANARY_PENALTY_PER_LIE ** result.canary_lies
    result.round_score = normalised * penalty
    return result


def update_ema(previous: float, round_score: float) -> float:
    return (1.0 - EMA_ALPHA) * previous + EMA_ALPHA * round_score


def weights_from_ema(ema_by_miner: dict) -> dict:
    """Weights proportional to EMA, normalised to sum to one.

    A miner at zero gets weight zero. If everyone is at zero the
    validator sets no weights rather than inventing some.
    """
    total = sum(max(0.0, v) for v in ema_by_miner.values())
    if total <= 0:
        return {m: 0.0 for m in ema_by_miner}
    return {m: max(0.0, v) / total for m, v in ema_by_miner.items()}
