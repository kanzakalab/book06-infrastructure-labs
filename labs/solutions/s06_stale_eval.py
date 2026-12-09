"""Chapter 6, exercise 2: refuse a release whose evaluation is older than the baseline it was compared with.

    python3 labs/solutions/s06_stale_eval.py
"""

from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from ch06.pipeline import deployable  # noqa: E402


def deployable_fresh(rec: dict, baseline_evaluated_at: int) -> str:
    verdict = deployable(rec)
    if verdict == "deployable" and rec.get("evaluated_at", 0) < baseline_evaluated_at:
        return "refused: evaluation older than the production baseline"
    return verdict


if __name__ == "__main__":
    import hashlib
    import json
    body = {"kind": "prompt", "inputs": {"prompt": "2.6"}, "gate": "passed", "evaluated_at": 10}
    rec = {**body, "hash": hashlib.sha256(json.dumps(body, sort_keys=True).encode()).hexdigest()[:12]}
    print(deployable_fresh(rec, 5), "|", deployable_fresh(rec, 12))
