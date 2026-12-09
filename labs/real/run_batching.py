"""Chapter 13 on real tools: what batching buys on a real model server.

The lab's engine compares static and continuous batching on a simulated GPU. Here a real server (a second Ollama,
started with OLLAMA_NUM_PARALLEL=8, so it decodes up to eight answers in one batch and admits a new one as soon as
a slot frees) answers the same 64 requests of varied length, sent one at a time and then 2, 4, and 8 at once.
Sent one at a time, the server holds one answer per step, as a server without batching does.

    OLLAMA_HOST=127.0.0.1:11435 OLLAMA_NUM_PARALLEL=8 ollama serve &       # a second server; leave yours alone
    python3 labs/real/run_batching.py                                     # writes labs/real/measured_batching.json
"""

from __future__ import annotations

import json
import os
import random
import time
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

URL = os.environ.get("BATCH_URL", "http://127.0.0.1:11435")
MODEL = os.environ.get("BATCH_MODEL", "qwen2.5:3b")
OUT = Path(__file__).with_name("measured_batching.json")
REQUESTS, CONCURRENCY = 64, [1, 2, 4, 8]
TOPICS = ["refunds", "VAT on invoices", "credit notes", "bKash payments", "data retention", "annual plans"]


def workload(seed: int = 13) -> list[tuple[str, int]]:
    rng = random.Random(seed)
    return [(f"Explain Ledgerline's policy on {rng.choice(TOPICS)} to a new customer, in detail. (Request {i}.)",
             rng.choice([32, 64, 128, 256])) for i in range(REQUESTS)]


def call(prompt: str, limit: int) -> tuple[int, float]:
    body = {"model": MODEL, "prompt": prompt, "stream": False, "keep_alive": "10m",
            "options": {"num_predict": limit, "temperature": 0, "num_ctx": 2048}}
    t0 = time.monotonic()
    req = urllib.request.Request(f"{URL}/api/generate", data=json.dumps(body).encode(), headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=900) as resp:
        tokens = json.loads(resp.read())["eval_count"]
    return tokens, time.monotonic()


def run(at_once: int) -> dict:
    jobs = workload()
    start = time.monotonic()
    with ThreadPoolExecutor(max_workers=at_once) as pool:
        done = list(pool.map(lambda j: call(*j), jobs))
    seconds = time.monotonic() - start
    finish = sorted(t - start for _, t in done)
    tokens = sum(n for n, _ in done)
    return {"at once": at_once, "seconds": round(seconds, 1), "tokens": tokens,
            "tokens per second": round(tokens / seconds, 1), "mean finish s": round(sum(finish) / len(finish), 1)}


def main() -> dict:
    call("Warm up.", 8)
    result = {"model": MODEL, "requests": REQUESTS, "server": "Ollama, OLLAMA_NUM_PARALLEL=8", "runs": []}
    for n in CONCURRENCY:
        result["runs"].append(run(n))
        print(json.dumps(result["runs"][-1]), flush=True)
        OUT.write_text(json.dumps(result, indent=1) + "\n", encoding="utf-8")
    return result


if __name__ == "__main__":
    main()
