"""The probe engine. One fetch per target per round, fixed timeout,
no retries inside a round. Witness must never become a denial of
service with a token attached, so the manners are in the code.
"""
import os
import time
from urllib.parse import urlparse

import httpx

from .protocol import Observation, fingerprint_body

PROBE_TIMEOUT_SECONDS = 10.0
USER_AGENT = "WitnessSubnet/0.1 (+https://github.com/Goodluckigweze/witness)"


def make_client(target_url=None):
    """HTTP client for probing. Uses an explicit proxy from the
    environment when one is configured (some hosts only allow
    egress through a proxy), never for localhost targets, and
    never inherits the full proxy environment, which can contain
    entries httpx cannot parse."""
    proxy = os.environ.get("WITNESS_PROXY") or os.environ.get(
        "https_proxy") or os.environ.get("HTTPS_PROXY")
    host = urlparse(target_url).hostname if target_url else None
    if host in ("127.0.0.1", "localhost", "::1"):
        proxy = None
    return httpx.Client(
        timeout=PROBE_TIMEOUT_SECONDS,
        trust_env=False,
        proxy=proxy,
        follow_redirects=True,
        headers={"User-Agent": USER_AGENT},
    )


def classify_error(exc: Exception) -> str:
    if isinstance(exc, httpx.TimeoutException):
        return "timeout"
    if isinstance(exc, httpx.ConnectError):
        msg = str(exc).lower()
        if "name" in msg or "dns" in msg or "resolve" in msg:
            return "dns"
        return "connect"
    if isinstance(exc, httpx.TransportError):
        return "other"
    return "other"


def probe_target(target, client=None, clock=time.time) -> Observation:
    """Fetch one target once and record exactly what happened."""
    own_client = client is None
    client = client or make_client(target.url)
    started = time.monotonic()
    try:
        response = client.request(target.method, target.url)
        latency_ms = (time.monotonic() - started) * 1000.0
        return Observation(
            target_id=target.target_id,
            status_code=response.status_code,
            error_class="",
            latency_ms=round(latency_ms, 2),
            fingerprint=fingerprint_body(response.content),
            probed_at=clock(),
        )
    except Exception as exc:  # transport failure is an observation too
        latency_ms = (time.monotonic() - started) * 1000.0
        return Observation(
            target_id=target.target_id,
            status_code=0,
            error_class=classify_error(exc),
            latency_ms=round(latency_ms, 2),
            fingerprint="",
            probed_at=clock(),
        )
    finally:
        if own_client and client is not None:
            client.close()


def probe_all(targets, client=None):
    """Probe every assigned target once, in assignment order."""
    # One client per target so localhost canaries bypass any proxy
    # while real targets use it.
    return [probe_target(t, client=client) for t in targets]
