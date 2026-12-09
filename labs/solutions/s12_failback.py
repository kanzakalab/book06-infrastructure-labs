"""Chapter 12, exercise 1: the failback, including refilling the Dhaka caches.

    python3 labs/solutions/s12_failback.py
"""

from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

FAILBACK = {  # step: (minutes, depends on)
    "freeze writes in Chattogram": (5, []),
    "terraform Dhaka": (58, []),
    "restore Dhaka database from Chattogram": (35, ["terraform Dhaka", "freeze writes in Chattogram"]),
    "documents back to Dhaka": (40, ["terraform Dhaka"]),
    "weights into Dhaka caches": (25, ["terraform Dhaka"]),
    "index on Dhaka": (20, ["restore Dhaka database from Chattogram"]),
    "golden set on Dhaka, switch traffic": (15, ["index on Dhaka", "documents back to Dhaka", "weights into Dhaka caches"]),
}


def critical_path(steps: dict = FAILBACK) -> dict:
    done: dict[str, int] = {}
    while len(done) < len(steps):
        for s, (m, deps) in steps.items():
            if s not in done and all(d in done for d in deps):
                done[s] = max([done[d] for d in deps], default=0) + m
    writes_frozen = done["golden set on Dhaka, switch traffic"] - done["freeze writes in Chattogram"] + steps["freeze writes in Chattogram"][0]
    return {"minutes": max(done.values()), "writes frozen for": writes_frozen}


def frozen_if_terraform_first() -> dict:
    """Freeze writes only when Dhaka's infrastructure is ready."""
    steps = dict(FAILBACK)
    steps["freeze writes in Chattogram"] = (5, ["terraform Dhaka"])
    return critical_path(steps)


if __name__ == "__main__":
    print(critical_path(), frozen_if_terraform_first())
