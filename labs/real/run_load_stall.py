"""Chapter 13 on real tools: a closed-loop and an open-loop load test against a real model server that stalls.

The server is paused for STALL seconds in the middle of each run (`docker pause`), a stall as real as a GPU
driver reset or a garbage-collection pause. Closed loop: CLIENTS clients each send, wait for the answer, and
send again. Open loop: requests are sent on a Poisson schedule whatever the server does, as users do.

    python3 labs/real/run_load_stall.py      # needs Book 1's compose stack; writes labs/real/measured_load_stall.json
"""

from __future__ import annotations

import json
import os
import random
import subprocess
import threading
import time
import urllib.request
from pathlib import Path

URL = os.environ.get("OLLAMA_URL", "http://localhost:11434")
MODEL = os.environ.get("POLICYDESK_CHAT_MODEL", "qwen2.5:3b")
CONTAINER = os.environ.get("OLLAMA_CONTAINER", "real-ollama-1")
OUT = Path(__file__).with_name("measured_load_stall.json")
SECONDS, STALL_AT, STALL, CLIENTS = 60, 20, 10, 2


def call() -> float:
    body = {"model": MODEL, "prompt": "Reply with OK.", "stream": False, "keep_alive": "10m",
            "options": {"num_predict": 1, "temperature": 0}}
    req = urllib.request.Request(f"{URL}/api/generate", data=json.dumps(body).encode(),
                                 headers={"Content-Type": "application/json"})
    t0 = time.monotonic()
    with urllib.request.urlopen(req, timeout=120) as resp:
        resp.read()
    return time.monotonic() - t0


def stall_once(start: float) -> None:
    time.sleep(max(0.0, start + STALL_AT - time.monotonic()))
    subprocess.run(["docker", "pause", CONTAINER], check=True, capture_output=True)
    time.sleep(STALL)
    subprocess.run(["docker", "unpause", CONTAINER], check=True, capture_output=True)


def closed_loop(think: float) -> list[float]:
    lat: list[float] = []
    lock = threading.Lock()
    start = time.monotonic()

    def client() -> None:
        while time.monotonic() - start < SECONDS:
            d = call()
            with lock:
                lat.append(d)
            time.sleep(think)

    threads = [threading.Thread(target=client) for _ in range(CLIENTS)] + [threading.Thread(target=stall_once, args=(start,))]
    for t in threads:
        t.start()
    for t in threads:
        t.join()
    return lat


def open_loop(rate: float, seed: int = 13) -> list[float]:
    """Each request is measured from when it was due, not from when a client got round to sending it."""
    rng, lat, lock, threads = random.Random(seed), [], threading.Lock(), []
    start = time.monotonic()
    staller = threading.Thread(target=stall_once, args=(start,))
    staller.start()
    due = 0.0
    while due < SECONDS:
        due += rng.expovariate(rate)
        time.sleep(max(0.0, start + due - time.monotonic()))

        def one(d: float = due) -> None:
            call()
            with lock:
                lat.append(time.monotonic() - (start + d))

        th = threading.Thread(target=one)
        th.start()
        threads.append(th)
    for th in threads:
        th.join()
    staller.join()
    return lat


def summary(lat: list[float]) -> dict:
    lat = sorted(lat)
    return {"requests": len(lat), "median s": round(lat[len(lat) // 2], 2), "p99 s": round(lat[int(0.99 * (len(lat) - 1))], 2),
            "slow (over 2 s)": sum(x > 2 for x in lat), "max s": round(lat[-1], 2)}


def main() -> dict:
    call()                                              # load the model before timing anything
    service = sorted(call() for _ in range(10))[5]
    rate = 0.5 / service                                # half the server's capacity
    result = {"model": MODEL, "service_median_s": round(service, 3), "rate_per_s": round(rate, 2),
              "stall_s": STALL, "seconds": SECONDS,
              "closed loop": summary(closed_loop(think=max(0.0, CLIENTS / rate - service))),
              "open loop": summary(open_loop(rate))}
    OUT.write_text(json.dumps(result, indent=1) + "\n", encoding="utf-8")
    print(json.dumps(result, indent=1))
    return result


if __name__ == "__main__":
    main()
