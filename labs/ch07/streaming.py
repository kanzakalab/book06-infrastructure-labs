"""Networking for streaming answers: every hop's timeouts, buffering before the first byte, browser
connection limits, balancing long-lived connections, and certificates that expire. Placeholder values.

    python3 labs/ch07/streaming.py
"""

from __future__ import annotations

HOPS = [  # hop, owner, total timeout (s, None = none), idle timeout (s), buffers responses
    ("bank's outbound proxy", "Nilgiri", 120, 60, False),
    ("cage firewall", "Ledgerline", None, 300, False),
    ("ingress", "Ledgerline", 60, 60, True),
    ("answering service", "Ledgerline", None, 120, False),
]


def survives(hops, seconds: float, longest_silence: float, heartbeat: float | None = None) -> list[str]:
    """Hops that would cut a stream of this length and silence. A heartbeat caps the silence any hop sees."""
    silence = min(longest_silence, heartbeat) if heartbeat else longest_silence
    return [h[0] for h in hops if (h[2] is not None and seconds > h[2]) or silence > h[3]]


def fixed_hops():
    return [("bank's outbound proxy", "Nilgiri", None, 60, False), ("cage firewall", "Ledgerline", None, 300, False),
            ("ingress", "Ledgerline", 900, 120, False), ("answering service", "Ledgerline", None, 120, False)]


def first_byte_ms(buffered: bool, token_ms: float = 40.0, bytes_per_token: int = 6, buffer_bytes: int = 4096,
                  start_ms: float = 350.0) -> float:
    """A buffering proxy holds the response until its buffer fills."""
    if not buffered:
        return start_ms + token_ms
    return round(start_ms + token_ms * buffer_bytes / bytes_per_token)


def tabs_streaming(open_tabs: int, http2: bool, per_host: int = 6) -> int:
    """Streams that can run at once from one browser to one host. HTTP/1.1 allows a few connections per
    host; HTTP/2 multiplexes streams over one connection."""
    return open_tabs if http2 else min(open_tabs, per_host)


def balance(clients: int, servers: int, per_client: int, per_request: bool) -> list[int]:
    """Requests each server receives. Long-lived HTTP/2 connections balanced per connection stick each
    client to one server; balancing per request spreads them."""
    load = [0] * servers
    if per_request:
        for i in range(clients * per_client):
            load[i % servers] += 1
    else:
        for c in range(clients):
            load[c % servers] += per_client
    return load


def renew_due(certs: dict[str, tuple[int, int]], today: int) -> dict[str, str]:
    """(issued day, lifetime days): renew at two thirds of lifetime; alert if fewer than 7 days remain."""
    out = {}
    for name, (issued, life) in certs.items():
        left = issued + life - today
        out[name] = "expired" if left <= 0 else "alert" if left < 7 else "renew" if today >= issued + 2 * life / 3 else "ok"
    return out


CERTS = {"ingress": (0, 90), "model server mTLS": (40, 30), "internal CA": (0, 1825), "bank link": (0, 95)}

if __name__ == "__main__":
    print("ten minutes, 45 s silence, as found:", survives(HOPS, 600, 45))
    print("as found, with 15 s heartbeat:", survives(HOPS, 600, 45, 15))
    print("fixed hops, with heartbeat:", survives(fixed_hops(), 600, 45, 15))
    print("first byte ms, buffered:", first_byte_ms(True), "unbuffered:", first_byte_ms(False))
    print("streams from 9 tabs, HTTP/1.1:", tabs_streaming(9, False), "HTTP/2:", tabs_streaming(9, True))
    print("per connection:", balance(2, 3, 30, False), "per request:", balance(2, 3, 30, True))
    print("certificates on day 66:", renew_due(CERTS, 66))
