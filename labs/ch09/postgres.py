"""PostgreSQL with pgvector in production, in miniature: replication modes and lost writes at failover,
fencing an old primary, approximate vector search recall against probes, connection pooling, and how
long re-embedding takes. Placeholder figures, seeded.

    python3 labs/ch09/postgres.py
"""

from __future__ import annotations

import math
import random


def failover(mode: str, writes_per_s: int = 40, lag_s: float = 0.8, seconds: int = 60, fail_at: int = 30) -> dict:
    """The primary dies at `fail_at`. Asynchronous replicas confirm writes before they reach the replica,
    so the last `lag_s` of writes are lost on promotion; synchronous ones wait for the replica and lose
    none, at a cost in commit latency."""
    acknowledged = writes_per_s * fail_at
    lost = int(writes_per_s * lag_s) if mode == "async" else 0
    commit_ms = 2.0 if mode == "async" else 2.0 + 1.2      # one more round trip inside the cage
    return {"mode": mode, "acknowledged": acknowledged, "lost": lost, "commit ms": commit_ms}


class Primary:
    """A database that accepts a write only if the caller's fencing token is the newest it has seen."""

    def __init__(self):
        self.highest = 0
        self.rows = []

    def write(self, token: int, row: str) -> bool:
        if token < self.highest:
            return False
        self.highest = token
        self.rows.append(row)
        return True


def split_brain(fenced: bool) -> dict:
    """The old primary comes back after a network partition and believes it is still primary."""
    storage = Primary()
    old, new = 1, 2
    storage.write(new, "new primary: invoice 101")
    accepted = storage.write(old if fenced else new, "old primary: invoice 101, different total")
    return {"fenced": fenced, "conflicting write accepted": accepted, "rows": len(storage.rows)}


def vectors(n: int = 2000, dim: int = 24, seed: int = 91) -> list[list[float]]:
    rng = random.Random(seed)
    centres = [[rng.gauss(0, 1) for _ in range(dim)] for _ in range(20)]
    out = []
    for i in range(n):
        c = centres[i % 20]
        out.append([x + rng.gauss(0, 1.0) for x in c])
    return out


def dist(a, b) -> float:
    return math.sqrt(sum((x - y) ** 2 for x, y in zip(a, b)))


def ivf_recall(probes: int, lists: int = 64, k: int = 10, queries: int = 40, seed: int = 92) -> float:
    """An inverted-file index: points are grouped around list centres; a query searches only the
    `probes` nearest lists. Recall is the share of the true top k it finds."""
    data = vectors()
    rng = random.Random(seed)
    centres = [data[i] for i in rng.sample(range(len(data)), lists)]
    for _ in range(3):                                       # a few rounds of k-means
        groups = [[] for _ in centres]
        for i, v in enumerate(data):
            groups[min(range(lists), key=lambda c: dist(v, centres[c]))].append(i)
        centres = [[sum(data[i][d] for i in g) / len(g) for d in range(len(data[0]))] if g else centres[j]
                   for j, g in enumerate(groups)]
    found = 0
    for q in rng.sample(range(len(data)), queries):
        qv = [x + rng.gauss(0, 0.3) for x in data[q]]
        truth = set(sorted(range(len(data)), key=lambda i: dist(qv, data[i]))[:k])
        near = sorted(range(lists), key=lambda c: dist(qv, centres[c]))[:probes]
        cand = [i for c in near for i in groups[c]]
        got = set(sorted(cand, key=lambda i: dist(qv, data[i]))[:k])
        found += len(truth & got)
    return round(found / (k * queries), 3)


def pool(pods: int, per_pod: int, max_connections: int = 200, pooler: bool = False, pooled: int = 40) -> dict:
    """Connections the database must hold. A pooler multiplexes the pods' connections onto a few."""
    wanted = pods * per_pod
    held = pooled if pooler else wanted
    return {"wanted": wanted, "held": held, "refused": max(0, held - max_connections)}


def reembed_hours(documents: int, chunks_per_doc: int = 40, ms_per_chunk: float = 6.0, gpus: int = 1) -> float:
    return round(documents * chunks_per_doc * ms_per_chunk / 1000 / 3600 / gpus, 1)


if __name__ == "__main__":
    for m in ("async", "sync"):
        print("failover:", failover(m))
    print("split brain:", split_brain(False), split_brain(True))
    for p in (1, 2, 4, 8):
        print(f"probes {p}: recall@10 {ivf_recall(p)}")
    print("pool, 30 pods x 10:", pool(30, 10), "with a pooler:", pool(30, 10, pooler=True))
    print("re-embed 120,000 documents:", reembed_hours(120_000), "h on 1 GPU,", reembed_hours(120_000, gpus=4), "h on 4")
