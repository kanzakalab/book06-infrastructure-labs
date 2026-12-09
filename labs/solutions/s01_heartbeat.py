"""Chapter 1, exercise 1: a heartbeat during silences makes a 30-second idle timeout cut nothing.

    python3 labs/solutions/s01_heartbeat.py
"""

from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from ch01.profile import cut, requests  # noqa: E402


def with_heartbeat(interval: float = 10.0) -> dict:
    reqs = [{**r, "gap": min(r["gap"], interval)} for r in requests()]
    return {"idle 30 without": cut(requests(), None, 30), "idle 30 with": cut(reqs, None, 30)}


if __name__ == "__main__":
    print(with_heartbeat())
