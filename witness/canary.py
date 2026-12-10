"""Canary endpoints: the validator's secret ground truth.

A canary is an ordinary HTTP endpoint whose true state the
validator sets and flips without warning: up, down, slow, or
answering with a wrong body. Miners cannot tell a canary from a
real target. After each round the validator publishes which
targets were canaries and what state each was in, so any
punishment can be audited after the fact.
"""
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

CANARY_BODY = b"witness canary ok\n"
WRONG_BODY = b"this is not the body you are looking for\n"

STATES = ("up", "down", "slow", "wrong_body")


class Canary:
    """One flippable endpoint. State changes are recorded with the
    wall-clock time so the flip history can be published."""

    def __init__(self, name, state="up", slow_seconds=3.0):
        assert state in STATES
        self.name = name
        self.state = state
        self.slow_seconds = slow_seconds
        self.history = [(time.time(), state)]
        self._lock = threading.Lock()

    def flip(self, state):
        assert state in STATES
        with self._lock:
            self.state = state
            self.history.append((time.time(), state))

    @property
    def is_up(self):
        return self.state in ("up", "slow")

    def expected_fingerprint(self):
        from .protocol import fingerprint_body
        if self.state == "up" or self.state == "slow":
            return fingerprint_body(CANARY_BODY)
        return ""


def make_handler(canary: Canary):
    class Handler(BaseHTTPRequestHandler):
        def log_message(self, *args):
            pass

        def do_GET(self):
            state = canary.state
            if state == "down":
                self.send_response(503)
                self.end_headers()
                self.wfile.write(b"service unavailable\n")
            elif state == "slow":
                time.sleep(canary.slow_seconds)
                self.send_response(200)
                self.end_headers()
                self.wfile.write(CANARY_BODY)
            elif state == "wrong_body":
                self.send_response(200)
                self.end_headers()
                self.wfile.write(WRONG_BODY)
            else:
                self.send_response(200)
                self.end_headers()
                self.wfile.write(CANARY_BODY)
    return Handler


def serve_canary(canary: Canary, host="127.0.0.1", port=0):
    """Start a canary server. Returns (server, url). Port 0 picks a
    free port, which is what tests and local rounds want."""
    server = ThreadingHTTPServer((host, port), make_handler(canary))
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    actual_port = server.server_address[1]
    return server, f"http://{host}:{actual_port}/health"
