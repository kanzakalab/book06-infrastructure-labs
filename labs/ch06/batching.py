"""CI/CD, continued: how many changes to put in one release, measured by how often a release goes wrong and
how long it takes to find which change did it. Rates are placeholders.

    python3 labs/ch06/batching.py
"""

from __future__ import annotations

import math


def release(changes: int, bad_share: float = 0.03, build_test_min: float = 18.0) -> dict:
    """A release of `changes` changes fails if any is bad. Finding the bad one by bisection takes about log2(changes)
    further builds."""
    fails = 1 - (1 - bad_share) ** changes
    bisect = math.ceil(math.log2(changes)) if changes > 1 else 0
    return {"changes": changes, "chance it fails": round(fails, 2), "builds to find the culprit": bisect,
            "minutes to find it": round(bisect * build_test_min)}


if __name__ == "__main__":
    for n in (1, 5, 20, 60):
        print(release(n))
