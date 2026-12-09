"""Pipelines, continued: writing a change and its event without losing either, partitions and a hot key,
and a compacted topic from which the index can be rebuilt. Rates and sizes are placeholders.

    python3 labs/ch10/flow.py
"""

from __future__ import annotations

import hashlib
import random

# --- 9. The outbox ---------------------------------------------------------------------------------------------

def uploads(n: int = 2000, crash: float = 0.01, mode: str = "dual", seed: int = 101) -> dict:
    """Each upload saves the document and must produce one event. 'dual': the service commits the row, then
    publishes; a crash between the two loses the event, and a crash after publishing but before the commit's
    acknowledgement makes the client retry, producing a phantom second event. 'outbox': the row and its event are
    committed in one transaction; a relay publishes from the outbox table and marks each sent, at least once."""
    rng = random.Random(seed)
    lost = phantom = 0
    for _ in range(n):
        r = rng.random()
        if mode == "dual":
            if r < crash / 2:
                lost += 1
            elif r < crash:
                phantom += 1
        # outbox: a crash before commit loses both row and event together (the client retries); after commit the
        # relay will publish, possibly twice, and the consumer's version check (Section on redelivery) absorbs it.
    return {"documents without an event": lost, "events without a new document": phantom}


# --- 10. Partitions and a hot key -------------------------------------------------------------------------------

def partition(key: str, partitions: int) -> int:
    return int(hashlib.sha256(key.encode()).hexdigest(), 16) % partitions


def lag_minutes(events: dict[str, int], partitions: int, per_minute: int = 30) -> dict:
    """Events by key, spread by hash over partitions, each consumed by one consumer at `per_minute`.
    Returns the minutes until each partition is drained; the slowest sets when the index is current."""
    load = [0] * partitions
    for key, n in events.items():
        load[partition(key, partitions)] += n
    return {"slowest partition min": round(max(load) / per_minute, 1), "even spread min": round(sum(load) / partitions / per_minute, 1)}


def morning(hot: int = 0) -> dict[str, int]:
    """A morning's changes: 300 documents changed a few times each, plus a fee schedule of `hot` chunks re-uploaded, keyed by document."""
    ev = {f"circular-{i}": 3 for i in range(300)}
    ev["fee-schedule"] = ev.get("fee-schedule", 0) + hot
    return ev


def split_key(events: dict[str, int], key: str, parts: int) -> dict[str, int]:
    """Key a large document's events by chunk instead of document, so they spread over partitions."""
    out = {k: v for k, v in events.items() if k != key}
    for i in range(parts):
        out[f"{key}#chunk-{i}"] = events[key] // parts
    return out


# --- 11. A compacted topic -------------------------------------------------------------------------------------

def compacted(events: list[tuple[str, str | None]]) -> dict[str, str]:
    """Keep the latest value per key; a tombstone (None) removes the key once compaction runs."""
    latest: dict[str, str | None] = {}
    for key, value in events:
        latest[key] = value
    return {k: v for k, v in latest.items() if v is not None}


def history(days: int = 365, docs: int = 2800, seed: int = 102) -> list[tuple[str, str | None]]:
    rng = random.Random(seed)
    out = []
    for d in range(days):
        for _ in range(40):
            doc = f"doc-{rng.randrange(docs)}"
            out.append((doc, None if rng.random() < 0.05 else f"v{d}"))
    return out


def rebuild_minutes(records: int, per_minute: int = 6000) -> float:
    return round(records / per_minute, 1)


if __name__ == "__main__":
    print("dual write:", uploads(), "outbox:", uploads(mode="outbox"))
    print("normal morning, 12 partitions:", lag_minutes(morning(), 12))
    print("400-chunk fee schedule re-uploaded:", lag_minutes(morning(400), 12))
    print("keyed by chunk:", lag_minutes(split_key(morning(400), "fee-schedule", 40), 12))
    h = history()
    c = compacted(h)
    print(f"log {len(h)} events, compacted {len(c)} keys; rebuild {rebuild_minutes(len(h))} vs {rebuild_minutes(len(c))} min")
