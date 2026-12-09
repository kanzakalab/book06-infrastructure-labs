"""Chapter 0, exercise 2: the prefill of long questions adds to the GPUs the bank needs.

    python3 labs/solutions/s00_prefill.py
"""

from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from ch00.sovereign import step_ms  # noqa: E402


def gpus(peak: float = 5, answer_tokens: int = 300, prompt_tokens: int = 1500, per_gpu: int = 26,
         prefill_tokens_per_s: float = 9000.0) -> dict:
    decode_s = answer_tokens / (1000 / step_ms(per_gpu))
    prefill_s = prompt_tokens / prefill_tokens_per_s
    concurrent = peak * (decode_s + prefill_s)
    need = -(-concurrent // per_gpu)
    return {"seconds per answer": round(decode_s + prefill_s, 1), "concurrent": round(concurrent, 1), "gpus with a spare": int(need) + 1}


def tipping_prompt(step: int = 500) -> int:
    """Shortest question, in tokens, at which the peak needs another GPU."""
    base, n = gpus()["gpus with a spare"], 0
    while gpus(prompt_tokens=n)["gpus with a spare"] == base:
        n += step
    return n


if __name__ == "__main__":
    print(gpus(prompt_tokens=0), gpus(), {"question tokens for a fifth GPU": tipping_prompt()}, sep="\n")
