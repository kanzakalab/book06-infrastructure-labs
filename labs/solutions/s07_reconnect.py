"""Chapter 7, exercise 2: clients that reconnect every hundred requests even out the load.

    python3 labs/solutions/s07_reconnect.py
"""

from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

def reconnecting(clients: int = 30, servers: int = 3, rounds: int = 6, per_round: int = 100) -> list[list[int]]:
    """Clients start stuck to the first two servers (the third was added later). Each reconnects after a round of
    `per_round` requests and is balanced to the least-loaded server by open connections."""
    where = [c % 2 for c in range(clients)]
    history = []
    for _ in range(rounds):
        load = [0] * servers
        for s in where:
            load[s] += per_round
        history.append(load)
        open_conn = [0] * servers
        for c in range(clients):
            where[c] = min(range(servers), key=open_conn.__getitem__)
            open_conn[where[c]] += 1
    return history


if __name__ == "__main__":
    for r, load in enumerate(reconnecting()):
        print(r, load)
