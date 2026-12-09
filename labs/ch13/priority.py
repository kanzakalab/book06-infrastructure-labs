"""Inference engines, continued: when branch questions and batch work share an engine, the engine must know
which to serve first. Arrivals are placeholders.

    python3 labs/ch13/priority.py
"""

from __future__ import annotations

import random


def waits(priority: bool, slots: int = 26, seconds: int = 300, branch_rate: float = 1.8, batch_backlog: int = 400,
          answer_s: int = 11, seed: int = 133) -> dict:
    """Slots free as answers finish. Without priority the engine admits in arrival order, and a batch backlog
    submitted at once fills the queue ahead of branch questions; with priority, branch questions go first."""
    rng = random.Random(seed)
    queue = [("batch", 0)] * batch_backlog
    busy: list[int] = []
    branch_waits = []
    for s in range(seconds):
        busy = [t for t in busy if t > s]
        for _ in range(sum(rng.random() < branch_rate / 4 for _ in range(4))):
            queue.append(("branch", s))
        if priority:
            queue.sort(key=lambda q: q[0] != "branch")
        while queue and len(busy) < slots:
            kind, t = queue.pop(0)
            if kind == "branch":
                branch_waits.append(s - t)
            busy.append(s + answer_s)
    branch_waits.sort()
    return {"branch questions answered": len(branch_waits),
            "median wait s": branch_waits[len(branch_waits) // 2] if branch_waits else None,
            "batch left": sum(k == "batch" for k, _ in queue)}


if __name__ == "__main__":
    print("arrival order:", waits(False))
    print("branch first:", waits(True))
