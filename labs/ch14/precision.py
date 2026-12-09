"""Multi-GPU, continued: the larger model's precision decides how many GPUs it needs and how much cache is left
for conversations. Sizes and scores are placeholders.

    python3 labs/ch14/precision.py
"""

from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from ch14.parallel import fits  # noqa: E402

SCORE = {16: 0.81, 8: 0.805, 4: 0.79}   # hardest-slice score by weight bits, from a run outside the cage


def options(params_b: float = 70, gpu_gb: float = 24.0, reserve_gb: float = 4.0) -> list[dict]:
    """For each precision, the fewest GPUs (1, 2, 4, or 8) the weights fit on, and the cache left per GPU."""
    out = []
    for bits in (16, 8, 4):
        gpus = next(g for g in (1, 2, 4, 8, 16) if fits(params_b, bits, g, gpu_gb, reserve_gb)["fits"])
        weights = fits(params_b, bits, gpus, gpu_gb, reserve_gb)["weights per gpu gb"]
        out.append({"bits": bits, "gpus": gpus, "cache gb per gpu": round(gpu_gb - weights - 2.0, 1),
                    "hardest-slice score": SCORE[bits]})
    return out


if __name__ == "__main__":
    for o in options():
        print(o)
