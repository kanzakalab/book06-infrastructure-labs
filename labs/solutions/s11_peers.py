"""Chapter 11, exercise 1: nodes that have the weights serve them to others.

    python3 labs/solutions/s11_peers.py
"""

from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from ch11.artifacts import fan_out  # noqa: E402


def peer_fan_out(nodes: int, weights_gb: float, store_gbps: float, node_gbps: float) -> float:
    """First the store serves as many nodes as its bandwidth allows at full node speed; then every node that has
    the weights serves one more, so the number with weights doubles each round."""
    first = max(1, min(nodes, int(store_gbps // node_gbps)))
    round_s = weights_gb * 8 / node_gbps
    have, rounds = first, 1
    while have < nodes:
        have *= 2
        rounds += 1
    return round(rounds * round_s, 1)


if __name__ == "__main__":
    for n in (4, 16, 64):
        print(n, "nodes: store only", fan_out(n, 8, 10, 10), "s; with peers", peer_fan_out(n, 8, 10, 10), "s")
