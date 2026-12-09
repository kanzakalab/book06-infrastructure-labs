"""Chapter 10, exercise 2: consumer lag per partition, as events produced minus events processed.

    python3 labs/solutions/s10_lag.py
"""

from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

def lag(produced: dict[int, int], processed: dict[int, int], per_minute: int = 30) -> dict[int, dict]:
    return {p: {"events behind": produced[p] - processed.get(p, 0),
                "minutes behind": round((produced[p] - processed.get(p, 0)) / per_minute, 1)} for p in produced}


if __name__ == "__main__":
    out = lag({0: 1200, 1: 1180, 2: 1640}, {0: 1195, 1: 1180, 2: 1190})
    print(out, "worst:", max(out, key=lambda p: out[p]["events behind"]))
