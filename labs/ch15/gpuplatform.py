"""A GPU platform on Kubernetes: node readiness that waits for the GPU stack, slicing with and without
memory isolation, a day of serving and batch work with and without priority and preemption, and a model
registry whose lifecycle a program enforces. Placeholder figures.

    python3 labs/ch15/gpuplatform.py
"""

from __future__ import annotations

STACK = ["driver", "container toolkit", "device plugin", "monitoring exporter"]


def node_ready(installed: list[str], gate: bool) -> bool:
    """With a gate, a GPU node accepts GPU pods only when its whole stack is installed and checked."""
    return all(c in installed for c in STACK) if gate else True


def share(mode: str, workloads: list[float], card_gb: float = 24.0) -> dict:
    """Two kinds of sharing. Time slicing lets workloads take turns on the whole card with no memory limit
    of their own; partitioning gives each a fixed slice of memory and compute."""
    if mode == "time slicing":
        crashed = sum(workloads) > card_gb
        return {"mode": mode, "crashed": ["all"] if crashed else []}
    slice_gb = card_gb / len(workloads)
    return {"mode": mode, "crashed": [i for i, w in enumerate(workloads) if w > slice_gb]}


DEMAND = [1, 1, 1, 1, 1, 1, 1, 1, 2, 3, 3, 3, 2, 3, 3, 3, 2, 1, 1, 1, 1, 1, 1, 1]   # GPUs serving needs, by hour
BATCH = [("judge yesterday's answers", 20, 2, 5), ("re-embed changed circulars", 21, 1, 3),
         ("tuning experiment", 22, 2, 12), ("golden-set runs", 1, 1, 2)]           # name, start hour, gpus, hours


def day(priority: bool, gpus: int = 4) -> dict:
    """Hour by hour from 18:00. Batch jobs start on free GPUs once submitted. Without priority they keep
    their GPUs until done; with priority, serving preempts the longest job, which checkpoints and resumes
    later with the hours it had left."""
    hours = list(range(18, 24)) + list(range(0, 18))
    left = {name: h for name, _, _, h in BATCH}
    size = {name: g for name, _, g, _ in BATCH}
    submitted = {name: (start - 18) % 24 for name, start, _, _ in BATCH}
    running: list[str] = []
    short, done = 0, []
    for i, h in enumerate(hours):
        need = DEMAND[h]
        if priority:
            while running and sum(size[j] for j in running) + need > gpus:
                running.remove(max(running, key=lambda j: left[j]))
        for name in left:
            if name in running or name in done or submitted[name] > i:
                continue
            busy = sum(size[j] for j in running)
            if busy + size[name] + (need if priority else 0) <= gpus:
                running.append(name)
        short += max(0, need - (gpus - sum(size[j] for j in running)))
        for name in list(running):
            left[name] -= 1
            if left[name] == 0:
                running.remove(name)
                done.append(name)
    return {"priority": priority, "serving gpu-hours short": short, "finished": sorted(done)}


STATES = ["candidate", "staging", "production", "deprecated", "retired"]


def transition(model: dict, to: str, production_pointer: str) -> str:
    frm = model["state"]
    if STATES.index(to) != STATES.index(frm) + 1:
        return f"refused: {frm} cannot become {to}"
    if to == "production" and not model.get("gate passed"):
        return "refused: no passed gate record"
    if to == "retired" and model["name"] == production_pointer:
        return "refused: still the production model"
    model["state"] = to
    return to


if __name__ == "__main__":
    print("node ready without gate:", node_ready(["driver"], False), "| with gate:", node_ready(["driver"], True),
          "| full stack:", node_ready(STACK, True))
    print(share("time slicing", [14, 12]), share("partitions", [10, 14]))
    print("day:", day(False))
    print("day:", day(True))
    m = {"name": "open-8b@v3", "state": "staging", "gate passed": False}
    print("promote without gate:", transition(m, "production", "open-8b@v2"))
    m["gate passed"] = True
    print("promote with gate:", transition(m, "production", "open-8b@v2"), "| skip to retired:",
          transition({"name": "x", "state": "staging"}, "retired", "y"))
    old = {"name": "open-8b@v2", "state": "deprecated"}
    print("retire the model still in production:", transition(old, "retired", "open-8b@v2"))
