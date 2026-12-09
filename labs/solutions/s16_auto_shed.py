"""Chapter 16, exercise 1: automatic shedding on room temperature, and when cooling must return.

    python3 labs/solutions/s16_auto_shed.py
"""

from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from ch16.sovereign import LEVELS  # noqa: E402


def automatic(minutes: int = 180, start: float = 26.0, limit: float = 35.0, rise: float = 0.11, loss: float = 0.05) -> int | None:
    t = start
    for m in range(1, minutes + 1):
        kw = LEVELS["full load"] if t < 30 else LEVELS["batch stopped"] if t < 32 else LEVELS["batch stopped, GPUs capped"]
        t += kw * rise - loss
        if t >= limit:
            return m
    return None


if __name__ == "__main__":
    print({"cooling must return by minute": automatic()})
