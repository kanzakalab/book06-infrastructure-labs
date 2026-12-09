"""Chapter 13, exercise 3: speculative decoding's speed-up for Nilgiri's language mix.

    python3 labs/solutions/s13_language_speedup.py
"""

from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from ch13.engine import speculative  # noqa: E402

ACCEPT = {"en": 0.8, "bn": 0.55, "banglish": 0.65}
MIX = {"en": 0.3, "bn": 0.6, "banglish": 0.1}


def by_language(k: int = 4) -> dict:
    s = {lang: speculative(a, k) for lang, a in ACCEPT.items()}
    return {**s, "mix": round(sum(MIX[lang] * s[lang] for lang in MIX), 2)}


if __name__ == "__main__":
    print(by_language())
