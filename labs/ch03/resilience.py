"""Kubernetes, continued: where replicas land decides what one failure takes away, and which pods a node
evicts first when its memory runs short. Nodes, feeds, and sizes are placeholders.

    python3 labs/ch03/resilience.py
"""

from __future__ import annotations

# --- 8. Failure domains ------------------------------------------------------------------------------------

NODES = {"g1": {"feed": "A", "gpu": True}, "g2": {"feed": "B", "gpu": True},
         "c1": {"feed": "A", "gpu": False}, "c2": {"feed": "A", "gpu": False}}   # c2 was cabled to feed A
SERVICES = {"model-server": (2, True), "api": (2, False), "gateway": (2, False), "retrieval": (2, False)}


def spread(policy: str, nodes: dict = NODES) -> dict[str, list[str]]:
    """Packed fills the first eligible node; 'node' spreads over nodes; 'feed' spreads over power feeds, then nodes.
    GPU nodes are tainted, so other services may use only the CPU nodes."""
    out = {}
    for svc, (replicas, gpu) in SERVICES.items():
        eligible = [n for n, v in nodes.items() if v["gpu"] == gpu]
        if policy == "feed":
            by_feed: dict[str, list[str]] = {}
            for n in eligible:
                by_feed.setdefault(nodes[n]["feed"], []).append(n)
            eligible = [n for group in zip(*by_feed.values()) for n in group] + \
                       [n for g in by_feed.values() for n in g[min(map(len, by_feed.values())):]]
        out[svc] = [eligible[0]] * replicas if policy == "packed" else [eligible[i % len(eligible)] for i in range(replicas)]
    return out


def worst_case(placement: dict[str, list[str]], nodes: dict = NODES) -> dict[str, dict[str, int]]:
    """Replicas left per service after losing any one node, and after losing either power feed."""
    by_node = {svc: min(sum(n != lost for n in where) for lost in nodes) for svc, where in placement.items()}
    by_feed = {svc: min(sum(nodes[n]["feed"] != f for n in where) for f in ("A", "B")) for svc, where in placement.items()}
    return {"one node lost": by_node, "one feed lost": by_feed}


# --- 9. Quality of service and eviction ---------------------------------------------------------------------

PODS = [  # name, memory request GB, limit GB (None = no limit), current use GB
    ("model-server", 40, 40, 39), ("retrieval", 6, 6, 5), ("api", 2, 4, 3.5), ("log-shipper", 0.5, 2, 1.8),
    ("debug-shell", None, None, 3), ("report-job", 1, None, 9),
]


def qos(request, limit) -> str:
    if request is None and limit is None:
        return "BestEffort"
    return "Guaranteed" if request == limit else "Burstable"


def evict(pods=PODS, node_gb: float = 56.0) -> list[str]:
    """When use exceeds the node, evict BestEffort first, then Burstable by how far use exceeds request."""
    rank = {"BestEffort": 0, "Burstable": 1, "Guaranteed": 2}
    order = sorted(pods, key=lambda p: (rank[qos(p[1], p[2])], -(p[3] - (p[1] or 0))))
    used, out = sum(p[3] for p in pods), []
    for name, *_ , use in order:
        if used <= node_gb:
            break
        out.append(name)
        used -= use
    return out


if __name__ == "__main__":
    for policy in ("packed", "node", "feed"):
        p = spread(policy)
        print(policy, p["api"], worst_case(p))
    recabled = {**NODES, "c2": {"feed": "B", "gpu": False}}
    print("feed, c2 recabled", worst_case(spread("feed", recabled), recabled))
    print({name: qos(r, l) for name, r, l, _ in PODS})
    print("evicted at 56 GB:", evict())
