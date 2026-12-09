"""Kubernetes, continued: quotas per namespace so that an experiment cannot take what production needs.
Requests and quotas are placeholders.

    python3 labs/ch03/quota.py
"""

from __future__ import annotations

QUOTA = {"production": {"gpu": 3, "memory": 160}, "bench": {"gpu": 1, "memory": 48}}


def admit(requests: list[tuple[str, str, int, int]], quota: dict | None = QUOTA, gpus: int = 4) -> dict:
    """Pods (namespace, name, GPUs, memory GB) in the order created. Without quotas the cluster admits whatever fits;
    with them, each namespace is also held to its own limit."""
    used: dict[str, list[int]] = {}
    total_gpu, admitted, refused = 0, [], []
    for ns, name, gpu, mem in requests:
        u = used.setdefault(ns, [0, 0])
        over_quota = quota is not None and (u[0] + gpu > quota[ns]["gpu"] or u[1] + mem > quota[ns]["memory"])
        if over_quota or total_gpu + gpu > gpus:
            refused.append(f"{ns}/{name}")
            continue
        u[0] += gpu
        u[1] += mem
        total_gpu += gpu
        admitted.append(f"{ns}/{name}")
    return {"admitted": admitted, "refused": refused}


MORNING = [("bench", "experiment-1", 1, 40), ("bench", "experiment-2", 1, 40), ("production", "model-1", 1, 40),
           ("production", "model-2", 1, 40), ("production", "model-3", 1, 40)]

if __name__ == "__main__":
    print("no quotas:", admit(MORNING, None))
    print("quotas:", admit(MORNING))
