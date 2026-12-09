"""Chapter 18, exercises 1 and 3: a failed power supply and measured data loss block the release.

    python3 labs/solutions/s18_supply.py
"""

from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from ch18.release import checks, decision  # noqa: E402


def gate(supplies_ok: dict[str, bool], drill_lost_writes: int) -> str:
    extra = [("every power supply healthy", all(supplies_ok.values())),
             ("drill lost no data", drill_lost_writes == 0)]
    return decision(checks() + extra)


if __name__ == "__main__":
    print(gate({"g1-psu1": True, "g1-psu2": True}, 0))
    print(gate({"g1-psu1": True, "g1-psu2": False}, 3))
