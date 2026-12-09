"""Streaming, continued: limiting long streams by how many are open rather than how many start each second,
and resuming a dropped stream instead of generating it again. Arrivals and rates are placeholders.

    python3 labs/ch07/admission.py
"""

from __future__ import annotations

import random

# --- 9. Limit what is open, not what starts -----------------------------------------------------------------------

def opening_burst(seconds: int = 600, seed: int = 7) -> list[int]:
    """Questions arriving each second around ten o'clock, when every branch opens at once."""
    rng = random.Random(seed)
    return [rng.choice((0, 1, 1, 2)) + (6 if 60 <= s < 180 else 0) for s in range(seconds)]


def admit(arrivals: list[int], mode: str, limit: int, answer_s: int = 11) -> dict:
    """'rate': at most `limit` new streams a second. 'open': at most `limit` streams open at once; others queue.
    Returns refused questions, the most streams open at once, and the longest wait in the queue."""
    open_until: list[int] = []
    queue: list[int] = []
    refused = peak = longest = 0
    for s, n in enumerate(arrivals):
        open_until = [t for t in open_until if t > s]
        if mode == "rate":
            started = min(n, limit)
            refused += n - started
            open_until += [s + answer_s] * started
        else:
            queue += [s] * n
            while queue and len(open_until) < limit:
                longest = max(longest, s - queue.pop(0))
                open_until.append(s + answer_s)
        peak = max(peak, len(open_until))
    return {"refused": refused, "peak open": peak, "longest wait s": longest, "still queued": len(queue)}


# --- 10. Resuming a dropped stream --------------------------------------------------------------------------------

def wasted_tokens(answers: int = 5000, tokens: int = 300, drop: float = 0.02, resume: bool = False,
                  seed: int = 7) -> dict:
    """A share of streams drop part-way. Without resume the client asks again and the answer is generated from
    the start; with resume it reconnects with the last event id and receives the rest from a short buffer."""
    rng = random.Random(seed)
    generated = delivered_twice = 0
    for _ in range(answers):
        generated += tokens
        if rng.random() < drop:
            at = rng.randint(1, tokens - 1)
            if resume:
                continue
            generated += tokens
            delivered_twice += at
    return {"generated": generated, "extra share": round(generated / (answers * tokens) - 1, 3),
            "tokens the user saw twice": delivered_twice}


if __name__ == "__main__":
    burst = opening_burst()
    print("peak arrivals per second:", max(burst))
    print("rate limit 6/s:", admit(burst, "rate", 6))
    print("open limit 52:", admit(burst, "open", 52))
    print("no limit:", admit(burst, "open", 10**6))
    print("without resume:", wasted_tokens(), "with resume:", wasted_tokens(resume=True))
