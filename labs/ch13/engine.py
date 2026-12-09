"""How an inference engine gets throughput: continuous against static batching, a paged key-value cache,
prefix caching, speculative decoding, constrained output, and finding the knee. A seeded simulation;
step times are placeholders.

    python3 labs/ch13/engine.py
"""

from __future__ import annotations

import json
import random


def jobs(n: int = 400, seed: int = 131) -> list[int]:
    """Output lengths in tokens: mostly short answers, some long."""
    rng = random.Random(seed)
    return [max(20, int(rng.lognormvariate(5.2, 0.7))) for _ in range(n)]


def batching(mode: str, lengths: list[int], slots: int = 32, step_ms: float = 30.0) -> dict:
    """Static batching starts a batch and waits for its longest member before starting the next.
    Continuous batching refills a slot the step after its sequence finishes."""
    t = 0.0
    finish = []
    if mode == "static":
        for i in range(0, len(lengths), slots):
            batch = lengths[i:i + slots]
            finish += [t + n * step_ms for n in batch]
            t += max(batch) * step_ms
        total = t
    else:
        queue = list(lengths)
        running = []                                          # remaining tokens per slot
        while queue or running:
            while queue and len(running) < slots:
                running.append(queue.pop(0))
            running = [r - 1 for r in running]
            t += step_ms
            finish += [t for r in running if r == 0]
            running = [r for r in running if r > 0]
        total = t
    tokens = sum(lengths)
    return {"mode": mode, "seconds": round(total / 1000, 1), "tokens per second": round(tokens / total * 1000),
            "mean finish s": round(sum(finish) / len(finish) / 1000, 1)}


def kv_slots(gpu_free_gb: float, mb_per_token: float, lengths: list[int], paged: bool, max_context: int = 4096,
             page_tokens: int = 16) -> int:
    """Concurrent sequences that fit. Reserving the maximum context for each wastes what short answers
    never use; paging allocates in small blocks as each sequence grows."""
    budget_mb = gpu_free_gb * 1000
    if not paged:
        return int(budget_mb // (max_context * mb_per_token))
    prompt = 1500
    avg = sum(prompt + n for n in lengths) / len(lengths)
    pages = -(-avg // page_tokens)
    return int(budget_mb // (pages * page_tokens * mb_per_token))


def prefix_saving(questions: int = 1000, system_tokens: int = 900, doc_tokens: int = 600, question_tokens: int = 60,
                  shared_doc_share: float = 0.4) -> float:
    """Share of prefill work avoided when the system prompt, and documents many questions retrieve, are
    cached once and reused."""
    full = questions * (system_tokens + doc_tokens + question_tokens)
    computed = system_tokens + questions * question_tokens + questions * doc_tokens * (1 - shared_doc_share)
    return round(1 - computed / full, 2)


def speculative(alpha: float, k: int, draft_cost: float = 0.1) -> float:
    """Speed-up from a small draft model proposing k tokens that the large model checks in one step.
    Expected tokens accepted per step is (1 - alpha^(k+1)) / (1 - alpha)."""
    accepted = (1 - alpha ** (k + 1)) / (1 - alpha)
    cost = 1 + k * draft_cost
    return round(accepted / cost, 2)


def outputs(n: int = 500, seed: int = 132, constrained: bool = False) -> float:
    """Share of tool-call outputs that parse. Unconstrained, a model sometimes adds prose or breaks the
    JSON; a grammar at the server allows only tokens that keep the output valid."""
    rng = random.Random(seed)
    ok = 0
    for i in range(n):
        if constrained or rng.random() > 0.04:
            text = json.dumps({"tool": "fee_lookup", "account": f"A{i}"})
        else:
            text = 'Sure! {"tool": "fee_lookup", "account": ' + f'"A{i}"' + "}"
        try:
            json.loads(text)
            ok += 1
        except json.JSONDecodeError:
            pass
    return round(ok / n, 3)


def knee(concurrency_levels=(4, 8, 16, 24, 32, 48, 64), prefill_ms: float = 180.0, base: float = 22.0,
         per_seq: float = 0.55, ttft_target: float = 1.0, tps_target: float = 20.0) -> list[dict]:
    """At each concurrency: time to first token rises as new prefills queue behind each other, and each
    user's tokens per second falls as the batch grows. The knee is the largest level meeting both targets."""
    rows = []
    for c in concurrency_levels:
        step = base + per_seq * c
        ttft = (prefill_ms + step * c / 8) / 1000
        rows.append({"concurrency": c, "ttft s": round(ttft, 2), "per user tps": round(1000 / step, 1),
                     "ok": ttft <= ttft_target and 1000 / step >= tps_target})
    return rows


if __name__ == "__main__":
    L = jobs()
    for m in ("static", "continuous"):
        print("batching:", batching(m, L))
    for paged in (False, True):
        print(f"sequences on 14 GB free, paged {paged}:", kv_slots(14, 0.131, L, paged))
    print("prefix caching saves:", prefix_saving())
    for a, k in ((0.6, 4), (0.8, 4), (0.8, 8)):
        print(f"speculative alpha {a} k {k}: x{speculative(a, k)}")
    print("parsable outputs, free:", outputs(), "constrained:", outputs(constrained=True))
    for r in knee():
        print("  ", r)
    print("knee:", max(r["concurrency"] for r in knee() if r["ok"]))
