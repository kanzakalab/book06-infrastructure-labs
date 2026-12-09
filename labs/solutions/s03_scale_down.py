"""Chapter 3, exercise 2: scale down only after the queue has been low for fifteen minutes.

    python3 labs/solutions/s03_scale_down.py
"""

from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from ch03.kube import desired  # noqa: E402


def run(queue_by_minute: list[int], delay: int = 15) -> list[int]:
    pods, low_since, out = 2, None, []
    for m, q in enumerate(queue_by_minute):
        want = desired(pods, q)
        if want > pods:
            pods, low_since = want, None
        elif want < pods:
            low_since = m if low_since is None else low_since
            if m - low_since >= delay:
                pods, low_since = want, None
        else:
            low_since = None
        out.append(pods)
    return out


QUEUE = [90] * 5 + [10] * 3 + [90] * 3 + [10] * 20

if __name__ == "__main__":
    print(run(QUEUE, 0))
    print(run(QUEUE, 15))
