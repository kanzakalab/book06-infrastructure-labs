"""Chapter 17, exercise 2: counting the cost of leaving each option.

    python3 labs/solutions/s17_leaving.py
"""

from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from ch17.tco import compare  # noqa: E402

LEAVE = {"cloud on demand": 300, "cloud reserved 3y": 2500, "budget provider": 900, "bare metal, local": 700,
         "own, colocated": 1200}


def with_exit(gpus: int = 4, busy: float = 400) -> dict:
    c = compare(gpus, busy)
    total = {k: v + LEAVE[k] for k, v in c.items()}
    return {"cheapest": min(total, key=total.get), "own": total["own, colocated"], "on demand": total["cloud on demand"]}


if __name__ == "__main__":
    print(with_exit(), with_exit(busy=300))
