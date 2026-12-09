"""Chapter 8, exercise 1: what a careless wildcard in the egress allowlist lets through.

    python3 labs/solutions/s08_wildcard.py
"""

from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from ch08.zerotrust import ATTEMPTS  # noqa: E402


def allowed(dest: str, rule: str) -> bool:
    if rule.startswith("*."):
        return dest.endswith(rule[1:])
    if rule.endswith("*"):
        return dest.startswith(rule[:-1])
    return dest == rule


def through(rules: list[str]) -> list[str]:
    return [d for d in ATTEMPTS if any(allowed(d, r) for r in rules)]


if __name__ == "__main__":
    print(through(["fee-api.nilgiri.internal", "circulars.nilgiri.internal"]))
    print(through(["fee-api.nilgiri.internal*", "circulars.nilgiri.internal"]))
