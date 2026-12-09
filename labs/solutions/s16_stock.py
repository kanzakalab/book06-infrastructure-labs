"""Chapter 16, exercise 3: the cost of spare stock against the cost of an outage.

    python3 labs/solutions/s16_stock.py
"""

from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from ch16.sovereign import landed, spares  # noqa: E402


def stock_cost(targets=(0.9, 0.99, 0.999), units: int = 4, rate: float = 0.05, lead_weeks: float = 10,
               unit_price: int = 220_000, duty: float = 0.25, freight: int = 15_000, outage_cost: int = 900_000) -> list[dict]:
    """For each target, the spares it needs, their landed cost, and the expected cost of running out in a lead time."""
    each = landed(unit_price, duty, freight)
    rows = []
    for t in targets:
        n = spares(units, rate, lead_weeks, t)
        rows.append({"target": t, "spares": n, "stock taka": n * each, "expected outage taka": round((1 - t) * outage_cost)})
    return rows


if __name__ == "__main__":
    for r in stock_cost():
        print(r)
