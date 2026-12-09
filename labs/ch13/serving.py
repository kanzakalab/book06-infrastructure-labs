"""Inference engines, continued: long prompts that stall everyone else's tokens, a cache that runs out of
pages, and a load test that hides the very delays it is meant to find. Times and sizes are placeholders.

    python3 labs/ch13/serving.py
"""

from __future__ import annotations

import random

# --- 9. Chunked prefill --------------------------------------------------------------------------------------------

def token_gaps(prompt_tokens: int = 8000, chunk: int | None = None, decode_ms: float = 30.0,
               prefill_ms_per_token: float = 0.12, steps: int = 60, arrive: int = 10) -> dict:
    """Thirty conversations are decoding; at step `arrive` a long question arrives. Without chunking its whole
    prefill runs in one step and every decoding user waits for it; with chunking, each step carries at most
    `chunk` prefill tokens beside the decode. Returns the longest gap between tokens for the decoding users
    and the newcomer's time to first token."""
    left, gaps, first = prompt_tokens, [], None
    t = 0.0
    for s in range(steps):
        step = decode_ms
        if s >= arrive and left > 0:
            take = left if chunk is None else min(chunk, left)
            step += take * prefill_ms_per_token
            left -= take
            if left == 0:
                first = t + step
        gaps.append(step)
        t += step
    start = sum(gaps[:arrive])
    return {"longest gap ms": round(max(gaps), 1), "newcomer first token ms": round(first - start, 1)}


# --- 10. Out of pages ----------------------------------------------------------------------------------------------

def run_out(blocks: int = 1200, block_tokens: int = 16, seqs: int = 48, prompt: int = 300, answers=(150, 900),
            policy: str = "preempt", seed: int = 131) -> dict:
    """Sequences grow a page at a time. 'reserve' admits a sequence only if its maximum answer fits; 'preempt'
    admits on its prompt alone and, when pages run out, evicts the newest sequence, whose work is recomputed later."""
    rng = random.Random(seed)
    lengths = [rng.randint(*answers) for _ in range(seqs)]
    need_max = -(-(prompt + answers[1]) // block_tokens)
    if policy == "reserve":
        return {"admitted at once": min(seqs, blocks // need_max), "recomputed tokens": 0}
    admitted = min(seqs, blocks // -(-prompt // block_tokens))
    active = list(range(admitted))
    done = [0] * seqs
    recomputed = 0
    while active:
        used = sum(-(-(prompt + done[i]) // block_tokens) for i in active)
        if used > blocks:
            victim = active.pop()
            recomputed += prompt + done[victim]
            done[victim] = 0
            continue
        for i in list(active):
            done[i] += 1
            if done[i] >= lengths[i]:
                active.remove(i)
    return {"admitted at once": admitted, "recomputed tokens": recomputed}


# --- 11. Open and closed load tests -------------------------------------------------------------------------------

def load_test(mode: str, seconds: int = 600, rate: float = 4.0, service_s: float = 0.25, slots: int = 4,
              stall_at: float = 300, stall_s: float = 20.0, seed: int = 132) -> dict:
    """A service with `slots` parallel slots that stalls once for `stall_s`. Closed loop: `slots` clients each wait
    for an answer, pause, and send the next, so during the stall they stop sending and record one slow request
    each. Open loop: requests arrive on schedule whatever the service does, as users do, and queue behind the stall."""
    rng = random.Random(seed)

    def begin(t: float) -> float:
        return stall_at + stall_s if stall_at <= t < stall_at + stall_s else t

    lat = []
    if mode == "closed":
        think = slots / rate - service_s
        for _ in range(slots):
            t = rng.uniform(0, think)
            while t < seconds:
                done = begin(t) + service_s
                lat.append(done - t)
                t = done + think
    else:
        free = [0.0] * slots
        t = 0.0
        while t < seconds:
            t += rng.expovariate(rate)
            i = min(range(slots), key=free.__getitem__)
            free[i] = begin(max(t, free[i])) + service_s
            lat.append(free[i] - t)
    lat.sort()
    return {"requests": len(lat), "p99 s": round(lat[int(0.99 * len(lat))], 2),
            "slow (over 2 s)": sum(x > 2 for x in lat)}


if __name__ == "__main__":
    print("whole prefill:", token_gaps(), "chunks of 512:", token_gaps(chunk=512))
    print("reserve maximum:", run_out(policy="reserve"), "preempt:", run_out())
    print("closed loop:", load_test("closed"), "open loop:", load_test("open"))
