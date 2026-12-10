"""Witness protocol types: targets, observations, commitments.

The commitment is the heart of the anti-copying design. A miner
hashes its full observation set with a secret salt and sends the
hash before any reveal is visible. The reveal must reproduce the
hash exactly or the round scores zero.
"""
import hashlib
import json
import secrets
from dataclasses import asdict, dataclass, field


@dataclass
class Target:
    target_id: str
    url: str
    difficulty: float = 1.0
    expect_status_class: int = 2
    fingerprint_rule: str = "none"  # none | exact
    method: str = "GET"

    def public_dict(self):
        return asdict(self)


@dataclass
class Observation:
    target_id: str
    status_code: int  # 0 means transport failure, see error_class
    error_class: str = ""  # timeout | dns | connect | tls | other
    latency_ms: float = 0.0
    fingerprint: str = ""
    probed_at: float = 0.0

    @property
    def is_up(self):
        return 200 <= self.status_code < 400

    def to_dict(self):
        return asdict(self)

    @classmethod
    def from_dict(cls, d):
        return cls(**{k: d[k] for k in cls.__dataclass_fields__ if k in d})


@dataclass
class RoundAssignment:
    round_id: str
    targets: list
    commit_deadline_block: int = 0
    reveal_deadline_block: int = 0

    def to_dict(self):
        return {
            "round_id": self.round_id,
            "targets": [t.public_dict() for t in self.targets],
            "commit_deadline_block": self.commit_deadline_block,
            "reveal_deadline_block": self.reveal_deadline_block,
        }

    @classmethod
    def from_dict(cls, d):
        return cls(
            round_id=d["round_id"],
            targets=[Target(**t) for t in d["targets"]],
            commit_deadline_block=d.get("commit_deadline_block", 0),
            reveal_deadline_block=d.get("reveal_deadline_block", 0),
        )


def canonical_observations(observations):
    """Stable byte form of an observation set, sorted by target."""
    rows = sorted((o.to_dict() for o in observations),
                  key=lambda r: r["target_id"])
    return json.dumps(rows, sort_keys=True, separators=(",", ":")).encode()


def make_commitment(observations, salt=None):
    """Return (commitment_hex, salt). Salt stays secret until reveal."""
    salt = salt or secrets.token_hex(16)
    digest = hashlib.sha256(
        canonical_observations(observations) + b"|" + salt.encode()
    ).hexdigest()
    return digest, salt


def verify_commitment(commitment, observations, salt):
    expected, _ = make_commitment(observations, salt=salt)
    return secrets.compare_digest(expected, commitment)


def fingerprint_body(body: bytes, prefix_len: int = 512) -> str:
    """Hash of a normalised body prefix. Never stores the body."""
    normalised = b" ".join(body[:prefix_len].split())
    return hashlib.sha256(normalised).hexdigest()[:16]
