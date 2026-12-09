"""Chapter 10, exercise 1: a malformed event is retried three times, then set aside.

    python3 labs/solutions/s10_dead_letter.py
"""

from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

def consume(events: list[dict], retries: int = 3) -> dict:
    applied, dead, attempts = [], [], 0
    for e in events:
        for attempt in range(retries + 1):
            attempts += 1
            if "doc" in e and "version" in e:
                applied.append(e["doc"])
                break
        else:
            dead.append(e)
    return {"applied": len(applied), "dead letters": len(dead), "attempts": attempts}


if __name__ == "__main__":
    print(consume([{"doc": 1, "version": 1}, {"version": 2}, {"doc": 3, "version": 1}]))
