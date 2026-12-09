"""Backup, restore, and disaster recovery: recovery objectives per store, point-in-time recovery to just
before a mistake, restoring an index or re-embedding it, verifying backups by restoring them, and a
drill into a second site. Placeholder figures.

    python3 labs/ch12/recovery.py
"""

from __future__ import annotations

import random

STORES = {  # store: (backup method, seconds between recovery points, restore minutes, objective RPO s, objective RTO min)
    "postgres": ("base backup + continuous log archive", 60, 35, 300, 60),
    "vector index": ("nightly snapshot", 86_400, 20, 86_400, 60),
    "kafka": ("replication only", None, None, 3600, 60),
    "object storage: documents": ("versioned copy to second site", 900, 40, 3600, 120),
    "object storage: models": ("manifests in git, weights at second site", 0, 25, 0, 60),
    "cluster config": ("git", 0, 58, 0, 60),
}


def objectives(stores: dict = STORES) -> dict[str, list[str]]:
    out = {}
    for name, (method, rpo, rto, want_rpo, want_rto) in stores.items():
        problems = []
        if rpo is None:
            problems.append("no recovery point")
        elif rpo > want_rpo:
            problems.append(f"loses up to {rpo} s, objective {want_rpo}")
        if rto is None:
            problems.append("no tested restore")
        elif rto > want_rto:
            problems.append(f"restores in {rto} min, objective {want_rto}")
        out[name] = problems
    return out


def pitr(events: list[tuple[int, str]], target: int) -> list[str]:
    """Restore the base backup, then replay the log up to (not including) the target second."""
    return [what for t, what in events if t < target]


EVENTS = [(10, "circular 41 updated"), (20, "circular 42 added"), (30, "fee table revised"),
          (31, "DELETE all circulars of type fee (mistake)"), (40, "circular 43 added")]


def index_route(chunks: int, restore_gb_per_min: float = 4.0, index_gb: float = 12.0, embed_per_s: float = 170.0,
                gpus: int = 2, source_changed: bool = False) -> dict:
    """Restore the index from its snapshot, or re-embed it from documents. A restored snapshot is only
    right if the embedding model and the documents are those it was built from."""
    restore = round(index_gb / restore_gb_per_min)
    reembed = round(chunks / embed_per_s / gpus / 60)
    choice = "re-embed" if source_changed else ("restore" if restore < reembed else "re-embed")
    return {"restore min": restore, "re-embed min": reembed, "choose": choice}


def verify_backups(backups: int = 30, corrupt_rate: float = 0.07, sample: int = 5, seed: int = 121) -> dict:
    """Restore a random sample each week. A backup is known good only once restored."""
    rng = random.Random(seed)
    bad = {i for i in range(backups) if rng.random() < corrupt_rate}
    tested = set(rng.sample(range(backups), sample))
    return {"corrupt": len(bad), "found by sampling": len(bad & tested), "known good": len(tested - bad)}


DRILL = {  # step: (minutes, depends on, worked in the first drill)
    "declare disaster, start runbook": (5, [], True),
    "terraform second site": (58, ["declare disaster, start runbook"], True),
    "restore postgres to last point": (35, ["terraform second site"], True),
    "documents from second-site copy": (40, ["terraform second site"], True),
    "weights into node caches": (25, ["terraform second site"], False),
    "re-embed or restore index": (20, ["restore postgres to last point"], True),
    "bank link to second site": (30, ["declare disaster, start runbook"], False),
    "policydesk ready and golden set": (15, ["re-embed or restore index", "documents from second-site copy",
                                             "weights into node caches", "bank link to second site"], True),
}


def drill(fixed: bool) -> dict:
    """Critical-path time of the drill; steps that failed in the first attempt block it."""
    done: dict[str, int] = {}
    failed = [s for s, (_, _, ok) in DRILL.items() if not ok and not fixed]
    for _ in DRILL:
        for s, (m, deps, ok) in DRILL.items():
            if s in done or s in failed or any(d not in done for d in deps):
                continue
            done[s] = max([done[d] for d in deps], default=0) + m
    finished = "policydesk ready and golden set" in done
    return {"finished": finished, "minutes": max(done.values()) if finished else None, "blocked by": failed}


if __name__ == "__main__":
    for k, v in objectives().items():
        print(f"{k:<26} {v or 'meets objectives'}")
    print("restore to second 31:", pitr(EVENTS, 31))
    print("index, 1.2M chunks:", index_route(1_200_000), "| embedding model changed:", index_route(1_200_000, source_changed=True))
    print("backup verification:", verify_backups())
    print("first drill:", drill(False))
    print("after fixes:", drill(True))
