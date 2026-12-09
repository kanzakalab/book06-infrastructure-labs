"""Chapter 14, exercise 3: four copies of the small model against one large model on four GPUs.

    python3 labs/solutions/s14_copies.py
"""

from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from ch13.engine import knee  # noqa: E402
from ch14.parallel import tensor_parallel  # noqa: E402


def compare() -> dict:
    per_gpu = max(r["concurrency"] for r in knee() if r["ok"])
    split = tensor_parallel(4, "pcie")
    return {"four copies, conversations at the knee": 4 * per_gpu,
            "one large model, step ms": split["step ms"], "large model's speed-up over one GPU": split["speed-up"]}


if __name__ == "__main__":
    print(compare())
