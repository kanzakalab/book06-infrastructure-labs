"""Chapter 2, exercise 1: images must declare a non-zero user and a read-only root file system.

    python3 labs/solutions/s02_readonly.py
"""

from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from ch02.images import FINAL_SPEC, lint  # noqa: E402


def lint_more(spec: dict) -> list[str]:
    problems = lint(spec)
    if str(spec.get("user", "0")) in ("0", "root"):
        problems.append("user id zero")
    if not spec.get("read_only_root"):
        problems.append("root file system writable")
    return problems


if __name__ == "__main__":
    print(lint_more(FINAL_SPEC), lint_more({**FINAL_SPEC, "read_only_root": True}))
