"""AI workloads, continued: a GPU's reported utilisation counts time when any work ran, not how much of the GPU
the work used. Figures are placeholders.

    python3 labs/ch01/utilisation.py
"""

from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from ch00.sovereign import step_ms  # noqa: E402


def gauges(batch: int, knee_batch: int = 50) -> dict:
    """'Utilisation' is the share of time a kernel was running: near full whenever anything is decoding. Throughput
    against what the GPU gives at the knee is the measure of how much of it is used."""
    tokens_s = batch * 1000 / step_ms(batch)
    best = knee_batch * 1000 / step_ms(knee_batch)
    return {"batch": batch, "reported utilisation": 0.98 if batch else 0.0, "share of knee throughput": round(tokens_s / best, 2)}


if __name__ == "__main__":
    for b in (1, 8, 26, 50):
        print(gauges(b))
