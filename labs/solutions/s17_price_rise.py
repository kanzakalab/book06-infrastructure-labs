"""Chapter 17, exercise 1: rented prices rise by a fifth each year; where is the new crossover?

    python3 labs/solutions/s17_price_rise.py
"""

from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from ch17 import tco as model  # noqa: E402


def crossover(rise: float = 0.0, gpus: int = 4) -> int:
    """Busy hours a month above which owning beats cloud on demand over 36 months, with the cloud's hourly price
    rising by `rise` each year (averaged over the three years)."""
    saved = model.OPTIONS["cloud on demand"]["hourly"]
    model.OPTIONS["cloud on demand"]["hourly"] = saved * sum((1 + rise) ** y for y in range(3)) / 3
    try:
        busy = 0
        while model.tco("own, colocated", gpus, busy) > model.tco("cloud on demand", gpus, busy):
            busy += 5
        return busy
    finally:
        model.OPTIONS["cloud on demand"]["hourly"] = saved


if __name__ == "__main__":
    print("crossover, busy hours a month:", crossover(), "->", crossover(0.2))
