"""Chapter 12, exercise 2: restoring the newest backup every night finds a broken one within a day.

    python3 labs/solutions/s12_nightly.py
"""

from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import random  # noqa: E402


def first_found(nights: int = 30, break_on: int = 11, sample: int = 5, nightly: bool = True, seed: int = 4) -> int | None:
    """From night `break_on`, every new backup is broken. Return the night it is first found."""
    rng = random.Random(seed)
    for n in range(nights):
        broken = set(range(break_on, n + 1))
        if nightly and n in broken:
            return n
        if n % 7 == 6 and broken & set(rng.sample(range(n + 1), min(sample, n + 1))):
            return n
    return None


if __name__ == "__main__":
    print({"weekly sample only": first_found(nightly=False), "plus nightly newest": first_found()})
