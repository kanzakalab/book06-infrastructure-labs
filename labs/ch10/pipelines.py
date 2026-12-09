"""Streaming pipelines for an index: change events from the document store, consumers that crash and
redeliver, ordering by key, replaying a week into a new index, schema compatibility, and a backfill
that does not starve live changes. Seeded simulations.

    python3 labs/ch10/pipelines.py
"""

from __future__ import annotations

import random


def week(seed: int = 101, docs: int = 300, changes: int = 2500) -> list[dict]:
    """A week of change events from the documents table: creates, edits, and deletions, each with the
    document's version after the change."""
    rng = random.Random(seed)
    version: dict[int, int] = {}                             # versions only grow, even across deletion
    live: set[int] = set()
    out = []
    for offset in range(changes):
        d = rng.randrange(docs)
        version[d] = version.get(d, 0) + 1
        if d in live and rng.random() < 0.08:
            live.discard(d)
            out.append({"offset": offset, "doc": d, "op": "delete", "version": version[d]})
            continue
        live.add(d)
        out.append({"offset": offset, "doc": d, "op": "upsert", "version": version[d]})
    return out


def truth(events: list[dict]) -> dict[int, int]:
    """What the index should contain: each live document at its latest version."""
    live: dict[int, int] = {}
    for e in events:
        if e["op"] == "delete":
            live.pop(e["doc"], None)
        else:
            live[e["doc"]] = e["version"]
    return live


def consume(events: list[dict], idempotent: bool, crash_every: int = 400, seed: int = 102) -> dict:
    """At-least-once delivery: a consumer crashes before committing its offset and reprocesses up to the
    last commit. Appending rows duplicates documents; upserting by document id does not."""
    rng = random.Random(seed)
    rows: list[tuple[int, int]] = []
    index: dict[int, int] = {}
    gone: dict[int, int] = {}
    committed = i = 0
    while i < len(events):
        e = events[i]
        if idempotent:
            seen = max(index.get(e["doc"], 0), gone.get(e["doc"], 0))
            if e["version"] > seen:                          # older or repeated events change nothing
                if e["op"] == "delete":
                    index.pop(e["doc"], None)
                    gone[e["doc"]] = e["version"]            # a tombstone, so a redelivered upsert cannot resurrect it
                else:
                    index[e["doc"]] = e["version"]
        else:
            if e["op"] == "upsert":
                rows.append((e["doc"], e["version"]))
        i += 1
        if i % 50 == 0:
            committed = i
        if i % crash_every == 0 and rng.random() < 0.9:
            i = committed - rng.randint(0, 40) if committed else 0   # redelivered from before the commit
            i = max(i, 0)
    if idempotent:
        return {"documents": len(index), "matches source": index == truth(events)}
    return {"documents": len(rows), "matches source": False}


def by_partition(events: list[dict], partitions: int, keyed: bool, seed: int = 103) -> bool:
    """Spread events across partitions and consume partitions in an interleaved order. Keyed by document,
    each document's events stay in order; spread round-robin, they may not. Returns whether the final
    index (applying blindly, without version checks) matches the source."""
    rng = random.Random(seed)
    parts: list[list[dict]] = [[] for _ in range(partitions)]
    for n, e in enumerate(events):
        parts[e["doc"] % partitions if keyed else n % partitions].append(e)
    index: dict[int, int] = {}
    cursors = [0] * partitions
    while any(c < len(p) for c, p in zip(cursors, parts)):
        k = rng.choice([j for j in range(partitions) if cursors[j] < len(parts[j])])
        e = parts[k][cursors[k]]
        cursors[k] += 1
        if e["op"] == "delete":
            index.pop(e["doc"], None)
        else:
            index[e["doc"]] = e["version"]
    return index == truth(events)


def compatible(old: dict, new: dict) -> list[str]:
    """Backward compatibility for consumers: a new schema may add optional fields, not remove or require."""
    problems = [f"removed {f}" for f in old if f not in new]
    problems += [f"new required {f}" for f, req in new.items() if f not in old and req]
    return problems


V1 = {"doc": True, "version": True, "text": True}
V2 = {"doc": True, "version": True, "text": True, "language": False}
V3 = {"doc": True, "version": True, "body": True}


def backfill(rate: int, live_per_min: int = 200, capacity_per_min: int = 1200, minutes: int = 60) -> dict:
    """A backfill shares the consumer with live changes. Live lag grows when the two exceed capacity."""
    lag = 0
    worst = 0
    for _ in range(minutes):
        lag = max(0, lag + live_per_min + rate - capacity_per_min)
        worst = max(worst, lag)
    live_wait = worst / capacity_per_min
    return {"backfill per min": rate, "worst live lag minutes": round(live_wait, 1)}


if __name__ == "__main__":
    ev = week()
    print("events:", len(ev), "live documents:", len(truth(ev)))
    print("appending rows:", consume(ev, False))
    print("upserting by id and version:", consume(ev, True))
    print("replay the week into a new index:", consume(ev, True, crash_every=10**9))
    print("round robin partitions, blind apply:", by_partition(ev, 6, False), "| keyed by document:", by_partition(ev, 6, True))
    print("schema v1->v2:", compatible(V1, V2), "| v1->v3:", compatible(V1, V3))
    for r in (600, 1000, 1400):
        print("backfill:", backfill(r))
