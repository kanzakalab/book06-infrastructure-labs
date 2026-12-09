"""When the data cannot leave, continued: what moving the model into the country does to the time before the
first word of an answer appears, for a question that calls the bank's own systems. Times are placeholders.

    python3 labs/ch00/nearby.py
"""

from __future__ import annotations


def first_token_ms(rtt_ms: float, tool_rtt_ms: float, tool_calls: int = 3, handshake_rtts: int = 2,
                   queue_ms: float = 40, prefill_ms: float = 180, tool_work_ms: float = 60) -> dict:
    """Branch to service: a new connection costs `handshake_rtts` round trips, the question one more. The agent then
    calls the bank's systems `tool_calls` times, each one round trip from wherever the service runs, before the
    model reads everything and produces its first token."""
    network = (handshake_rtts + 1) * rtt_ms
    tools = tool_calls * (tool_rtt_ms + tool_work_ms)
    total = network + queue_ms + tools + prefill_ms
    return {"network ms": round(network), "tools ms": round(tools), "first token ms": round(total),
            "share spent travelling": round((network + tool_calls * tool_rtt_ms) / total, 2)}


SITES = {  # branch to service, service to the bank's core systems (round trips, ms)
    "region abroad": (62, 62),
    "Dhaka cage": (9, 2),
}

if __name__ == "__main__":
    for site, (rtt, tool_rtt) in SITES.items():
        print(site, first_token_ms(rtt, tool_rtt))
    print("region abroad, connection reused:", first_token_ms(62, 62, handshake_rtts=0))
