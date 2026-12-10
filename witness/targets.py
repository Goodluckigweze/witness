"""The public target registry. Anyone can see what Witness probes
and reproduce a probe by hand. Canaries are not listed here; they
are published after each round with their flip history.

Registry policy: only endpoints whose owners want attestation, or
public infrastructure built for load. One probe per target per
round, fixed timeout, no retries.
"""
from .protocol import Target

REAL_TARGETS = [
    Target("example-com", "https://example.com/", difficulty=1.0),
    Target("iana-org", "https://www.iana.org/", difficulty=1.0),
    Target("github-api-zen", "https://api.github.com/zen",
           difficulty=1.5),
    Target("cloudflare-dns", "https://cloudflare-dns.com/dns-query",
           difficulty=1.5),
    Target("bittensor-docs", "https://www.bittensor.com/",
           difficulty=2.0),
    Target("hackquest", "https://www.hackquest.io/", difficulty=2.0),
]
