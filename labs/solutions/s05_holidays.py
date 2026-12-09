"""Chapter 5, exercise 1: the bank's holidays behave like weekends in the change window.

    python3 labs/solutions/s05_holidays.py
"""

from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from ch05.gitops import in_window  # noqa: E402

HOLIDAYS = {"12-16"}                 # month-day: the series keeps calendar years out of its examples


def window(day: str, hour: int, date: str) -> bool:
    return in_window("Sat" if date in HOLIDAYS else day, hour)


if __name__ == "__main__":
    print(window("Wed", 11, "12-16"), window("Wed", 11, "12-17"))
