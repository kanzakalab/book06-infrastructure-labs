"""Chapter 4, exercise 1: every stateful resource must declare a backup schedule.

    python3 labs/solutions/s04_backup_policy.py
"""

from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from ch04.iac import DESIRED, policy  # noqa: E402


def policy_more(env: str, desired: dict) -> list[str]:
    problems = policy(env, desired)
    missing = [k for k in desired if k.startswith(("database", "storage")) and not desired[k].get("backup")]
    return problems + [f"no backup schedule: {k}" for k in missing]


if __name__ == "__main__":
    print(policy_more("nilgiri", DESIRED))
    fixed = {k: ({**v, "backup": "nightly"} if k.startswith(("database", "storage")) else v) for k, v in DESIRED.items()}
    print(policy_more("nilgiri", fixed))
