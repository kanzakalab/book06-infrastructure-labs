"""Kubernetes for AI services: a deployment checked against the rules of Chapters 1 and 2, a rolling
update that cuts streams or drains them, a memory limit and the out-of-memory kill, GPU nodes kept for
GPU work, disruption budgets during a node drain, and queue-based replica counts.

    python3 labs/ch03/kube.py
"""

from __future__ import annotations

import json
import math
import random
from pathlib import Path

MANIFEST = Path(__file__).with_name("model-server.json")


def check(manifest: dict, worst_start: float = 176, p99_stream: float = 300) -> list[str]:
    """Rules for a model server's deployment."""
    spec = manifest["spec"]["template"]["spec"]
    c = spec["containers"][0]
    problems = []
    sp = c.get("startupProbe")
    if not sp or sp["periodSeconds"] * sp["failureThreshold"] < worst_start:
        problems.append("startup budget shorter than the worst start")
    if "/ready" in json.dumps(c.get("livenessProbe", {})):
        problems.append("liveness asks the model")
    if spec.get("terminationGracePeriodSeconds", 30) < p99_stream:
        problems.append("grace period shorter than a long stream")
    if "preStop" not in c.get("lifecycle", {}):
        problems.append("no drain before stopping")
    req, lim = c["resources"].get("requests", {}), c["resources"].get("limits", {})
    if req.get("memory") != lim.get("memory"):
        problems.append("memory request and limit differ")
    if lim.get("nvidia.com/gpu") and "@sha256:" not in c["image"]:
        problems.append("image not pinned by digest")
    if spec.get("nodeSelector", {}).get("pool") != "gpu":
        problems.append("not placed on the GPU pool")
    if manifest["spec"]["strategy"]["rollingUpdate"].get("maxUnavailable") != 0:
        problems.append("rollout may remove capacity")
    return problems


def careless() -> dict:
    """The bench week's deployment, before the rules."""
    m = json.loads(MANIFEST.read_text())
    s = m["spec"]["template"]["spec"]
    s["terminationGracePeriodSeconds"] = 30
    s.pop("nodeSelector")
    c = s["containers"][0]
    c.pop("startupProbe"); c["lifecycle"] = {}
    c["livenessProbe"] = {"httpGet": {"path": "/ready", "port": 8000}, "periodSeconds": 10, "failureThreshold": 3}
    c["resources"]["requests"]["memory"] = "8Gi"
    c["image"] = "registry.cage/model-server:5.1"
    m["spec"]["strategy"]["rollingUpdate"]["maxUnavailable"] = 1
    return m


# --- Rolling updates and long streams -------------------------------------------------------------------

def rollout(drain: bool, grace: float, pods: int = 3, seed: int = 81) -> dict:
    """Each old pod is stopped in turn while serving streams. Without drain it keeps taking new streams
    until killed; with drain it stops taking new ones and finishes those it has, up to the grace period."""
    rng = random.Random(seed)
    cut = finished = 0
    for _ in range(pods):
        in_flight = [rng.lognormvariate(2.6, 0.6) for _ in range(40)]       # seconds each has left
        late = [rng.uniform(0, grace) for _ in range(0 if drain else 25)]   # new streams arriving while it stops
        for left in in_flight:
            cut += left > grace
            finished += left <= grace
        for t in late:
            cut += t + rng.lognormvariate(2.6, 0.6) > grace
    return {"drain": drain, "grace s": grace, "streams cut": cut}


# --- Memory ------------------------------------------------------------------------------------------------

def oom(limit_gb: float, base_gb: float = 18.0, per_stream_gb: float = 0.06, streams: int = 90) -> int | None:
    """Host memory grows with streams in flight (buffers, tokenisation). The stream count at which the
    container passes its limit and is killed, or None if it never does."""
    for n in range(streams + 1):
        if base_gb + per_stream_gb * n > limit_gb:
            return n
    return None


# --- GPU nodes ---------------------------------------------------------------------------------------------

def place(pods: list[str], tainted: bool) -> dict:
    """Four GPU nodes and four CPU nodes. Without a taint, CPU pods spread onto GPU nodes too and take the
    CPU and memory the model servers need."""
    nodes = {f"gpu-{i}": [] for i in range(4)} | {f"cpu-{i}": [] for i in range(4)}
    for i, p in enumerate(pods):
        if p == "model":
            candidates = [n for n in nodes if n.startswith("gpu") and not any(x == "model" for x in nodes[n])]
        else:
            candidates = [n for n in nodes if tainted is False or n.startswith("cpu")]
        target = min(candidates, key=lambda n: (len(nodes[n]), n))
        nodes[target].append(p)
    return {"cpu pods on gpu nodes": sum(1 for n, ps in nodes.items() if n.startswith("gpu") for p in ps if p != "model")}


# --- Disruption budgets -------------------------------------------------------------------------------------

def drain_node(pods_on_node: int, replicas: int, min_available: int | None) -> dict:
    """Evict a node's model pods for maintenance. A budget allows evictions only while enough remain."""
    allowed = pods_on_node if min_available is None else max(0, min(pods_on_node, replicas - min_available))
    return {"evicted now": allowed, "left serving": replicas - allowed, "waiting": pods_on_node - allowed}


# --- Replicas from queue depth ---------------------------------------------------------------------------------

def desired(current: int, queue: int, target_per_pod: int = 20, lo: int = 2, hi: int = 4) -> int:
    """The horizontal autoscaler's rule, on queue depth: scale so each pod has about the target waiting,
    bounded by the GPUs that exist."""
    want = math.ceil(current * (queue / current) / target_per_pod) if current else lo
    return max(lo, min(hi, want))


if __name__ == "__main__":
    m = json.loads(MANIFEST.read_text())
    print("bench deployment:", check(careless()))
    print("final deployment:", check(m))
    for drain, grace in ((False, 30), (False, 330), (True, 30), (True, 330)):
        print("rollout:", rollout(drain, grace))
    for lim in (20, 24):
        print(f"memory limit {lim} GB: killed at", oom(lim), "streams")
    pods = ["model"] * 4 + ["api"] * 6 + ["worker"] * 6
    print("placement without taint:", place(pods, False), "with taint:", place(pods, True))
    print("drain without budget:", drain_node(2, 3, None), "with min available 2:", drain_node(2, 3, 2))
    print("replicas for queues 30, 90, 400:", [desired(2, q) for q in (30, 90, 400)])
