"""What makes an AI service different from an ordinary web service, measured on a simulated day of
PolicyDesk traffic: long streams, silent gaps, open connections, work that lands on the GPU, slow
starts, heavy artifacts, and idle capacity. Every figure is a placeholder from a seeded simulation.

    python3 labs/ch01/profile.py
"""

from __future__ import annotations

import random


# --- 1. Requests: short calls and long streams ---------------------------------------------------------

def requests(n: int = 20_000, seed: int = 71) -> list[dict]:
    """A mix of ordinary API calls and streamed answers. A streamed answer may pause while the agent
    runs a tool, so it has a longest silent gap as well as a total duration."""
    rng = random.Random(seed)
    out = []
    for _ in range(n):
        if rng.random() < 0.8:
            out.append({"kind": "api", "seconds": rng.lognormvariate(-3.2, 0.6), "gap": 0.0})
        else:
            tokens = int(rng.lognormvariate(5.6, 0.5))
            gap = rng.uniform(8, 45) if rng.random() < 0.15 else rng.uniform(0.05, 0.4)
            out.append({"kind": "stream", "seconds": 1.2 + tokens / 25 + gap, "gap": gap})
    return out


def pct(xs: list[float], q: float) -> float:
    xs = sorted(xs)
    return round(xs[int(q * (len(xs) - 1))], 2)


def shape(reqs: list[dict]) -> dict:
    out = {}
    for kind in ("api", "stream"):
        s = [r["seconds"] for r in reqs if r["kind"] == kind]
        out[kind] = {"share": round(len(s) / len(reqs), 2), "p50": pct(s, 0.5), "p99": pct(s, 0.99)}
    return out


def cut(reqs: list[dict], total_timeout: float | None, idle_timeout: float | None) -> int:
    """Streams a proxy would cut: by a limit on the whole request, or on silence between bytes."""
    n = 0
    for r in reqs:
        if r["kind"] != "stream":
            continue
        n += (total_timeout is not None and r["seconds"] > total_timeout) or \
             (idle_timeout is not None and r["gap"] > idle_timeout)
    return n


def open_connections(reqs: list[dict], per_second: float) -> dict:
    """Little's law per kind: connections held open at a given request rate."""
    out = {}
    for kind in ("api", "stream"):
        s = [r["seconds"] for r in reqs if r["kind"] == kind]
        share = len(s) / len(reqs)
        out[kind] = round(per_second * share * sum(s) / len(s), 1)
    return out


# --- 2. Where the work lands: CPU against GPU ------------------------------------------------------------

def autoscale(signal: str, minutes: int = 60, seed: int = 72) -> dict:
    """A burst of questions arrives. Each worker pod owns one GPU and uses little CPU while the GPU works.
    The scaler adds a pod (ready two minutes later) when its signal is high: CPU above 70 percent, or
    more than 20 questions waiting per pod."""
    rng = random.Random(seed)
    pods, starting, queue, waits, peak = 2, [], 0.0, [], 2
    for m in range(minutes):
        arrivals = 900 if 10 <= m < 40 else 200
        arrivals = int(arrivals * rng.uniform(0.9, 1.1))
        pods += sum(1 for s in starting if s == m)
        starting = [s for s in starting if s > m]
        capacity = pods * 300                                 # questions a pod's GPU answers a minute
        queue += arrivals
        served = min(queue, capacity)
        queue -= served
        waits.append(queue / capacity * 60)                   # seconds a newcomer waits behind the queue
        cpu = 0.25 * served / capacity                        # the CPU mostly waits for the GPU
        busy = cpu > 0.70 if signal == "cpu" else queue / pods > 20
        if busy and len(starting) == 0 and pods < 6:
            starting.append(m + 2)
        peak = max(peak, pods)
    return {"signal": signal, "peak pods": peak, "worst wait s": round(max(waits)), "minutes waiting over 10 s": sum(w > 10 for w in waits)}


# --- 3. Slow starts and probes -----------------------------------------------------------------------------

def start_seconds(image_gb: float, weights_gb: float, weights_cached: bool, gbps: float = 1.0,
                  load_gb_s: float = 2.0, warmup: float = 20.0) -> float:
    """Pull the image, fetch weights (unless the node already has them), load them to the GPU, warm up."""
    pull = image_gb * 8 / gbps
    fetch = 0 if weights_cached else weights_gb * 8 / gbps
    return round(pull + fetch + weights_gb / load_gb_s + warmup, 1)


def probe_outcome(start: float, initial_delay: float = 10, period: float = 10, failures: int = 3,
                  startup_budget: float | None = None) -> str:
    """A liveness probe that begins after `initial_delay` and restarts the pod after `failures` misses.
    With a startup probe, liveness waits until the model is ready or the startup budget runs out."""
    if startup_budget is not None:
        return "ready" if start <= startup_budget else "restarted"
    return "ready" if start <= initial_delay + period * failures else "restarted"


def restarts_in(minutes: int, start: float, **probe) -> int:
    """A pod that is always killed before it is ready restarts again and again."""
    if probe_outcome(start, **probe) == "ready":
        return 0
    budget = probe.get("initial_delay", 10) + probe.get("period", 10) * probe.get("failures", 3)
    return int(minutes * 60 // budget)


# --- 4. Idle capacity ----------------------------------------------------------------------------------------

def busy_share(gpus: int = 4, per_gpu_qpm: int = 300, seed: int = 73) -> dict:
    """A bank's working day: busy hours, quiet nights. GPUs are paid for every hour."""
    rng = random.Random(seed)
    profile = [0.02] * 8 + [0.4, 0.8, 0.9, 0.85, 0.6, 0.8, 0.9, 0.95, 0.7] + [0.1] * 7
    used = sum(min(1.0, p * rng.uniform(0.9, 1.1)) for p in profile)
    return {"gpu hours paid": gpus * 24, "gpu hours busy": round(gpus * used, 1), "busy share": round(used / 24, 2)}


if __name__ == "__main__":
    reqs = requests()
    print("shape:", shape(reqs))
    print("streams:", sum(r["kind"] == "stream" for r in reqs))
    for total, idle in ((30, None), (60, None), (None, 30), (300, 60)):
        print(f"cut with total {total}, idle {idle}:", cut(reqs, total, idle))
    print("open connections at 100 requests a second:", open_connections(reqs, 100))
    for sig in ("cpu", "queue"):
        print("autoscale:", autoscale(sig))
    for label, img, cached in (("weights in the image", 19.0, True), ("weights downloaded", 1.2, False),
                               ("weights cached on the node", 1.2, True)):
        s = start_seconds(img, 8.0, cached)
        print(f"{label}: start {s} s, default probe {probe_outcome(s)}, startup probe {probe_outcome(s, startup_budget=600)}")
    print("restarts in an hour, weights in the image:", restarts_in(60, start_seconds(19.0, 8.0, True)))
    print("idle:", busy_share())
