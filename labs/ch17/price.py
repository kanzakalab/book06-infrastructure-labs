"""Total cost of ownership, continued: the price per question that covers the cage's cost at the bank's volume,
and what a second customer on shared staff would change. Figures are placeholders.

    python3 labs/ch17/price.py
"""

from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from ch17.tco import tco  # noqa: E402


def price_per_question(questions_month: int, margin: float = 0.25, gpus: int = 4, busy: float = 230) -> float:
    """Taka per question that covers the owned cage over 36 months, plus a margin."""
    monthly = tco("own, colocated", gpus, busy) * 1000 / 36
    return round(monthly * (1 + margin) / questions_month, 2)


if __name__ == "__main__":
    for q in (200_000, 400_000, 800_000):
        print(f"{q} questions a month: {price_per_question(q)} taka each")
