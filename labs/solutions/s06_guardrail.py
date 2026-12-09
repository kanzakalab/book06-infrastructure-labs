"""Chapter 6, exercise 3: revert the prompt pointer when the canary branch's handoff rate rises.

    python3 labs/solutions/s06_guardrail.py
"""

from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

def watch(rates: list[float], baseline: float, margin: float = 0.03, minutes: int = 3) -> int | None:
    """Minute at which the pointer is reverted: the canary's handoff rate stays above baseline plus margin
    for `minutes` minutes in a row."""
    run = 0
    for m, r in enumerate(rates):
        run = run + 1 if r > baseline + margin else 0
        if run >= minutes:
            return m
    return None


if __name__ == "__main__":
    print(watch([0.05, 0.06, 0.11, 0.12, 0.13, 0.12], 0.05), watch([0.05, 0.09, 0.05, 0.06], 0.05))
