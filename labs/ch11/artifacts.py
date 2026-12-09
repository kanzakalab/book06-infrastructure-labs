"""Object storage and model artifacts: how long a cold start takes from the store, many nodes pulling at
once, chunked downloads that resume, copies against erasure coding, and retention that never deletes
what a release still needs. Placeholder figures.

    python3 labs/ch11/artifacts.py
"""

from __future__ import annotations

import hashlib
import math


def cold_start(weights_gb: float, link_gbps: float, cached: bool, load_s: float = 4.0, warmup_s: float = 20.0,
               schedule_s: float = 10.0) -> float:
    """Seconds from a pod scheduled on a new node to ready."""
    fetch = 0 if cached else weights_gb * 8 / link_gbps
    return round(schedule_s + fetch + load_s + warmup_s, 1)


def fan_out(nodes: int, weights_gb: float, store_gbps: float, node_gbps: float) -> float:
    """Seconds for every node to have the weights when all pull at once: limited by the store's total
    bandwidth or each node's link, whichever is slower."""
    per_node = min(node_gbps, store_gbps / nodes)
    return round(weights_gb * 8 / per_node, 1)


def chunks(data: bytes, size: int) -> list[tuple[bytes, str]]:
    return [(data[i:i + size], hashlib.sha256(data[i:i + size]).hexdigest()) for i in range(0, len(data), size)]


def download(manifest: list[str], source: list[bytes], fail_at: set[int], have: dict[int, bytes] | None = None) -> dict:
    """Fetch chunks listed in a manifest of checksums; a failed transfer stops the attempt, but chunks
    already verified are kept, so the next attempt resumes."""
    have = dict(have or {})
    for i, digest in enumerate(manifest):
        if i in have:
            continue
        if i in fail_at:
            return {"complete": False, "have": have}
        if hashlib.sha256(source[i]).hexdigest() == digest:
            have[i] = source[i]
    return {"complete": len(have) == len(manifest), "have": have}


def durability(scheme: str, disks: int = 12) -> dict:
    """Raw space per usable gigabyte, and how many disk failures a stripe survives."""
    if scheme == "three copies":
        return {"raw per usable": 3.0, "survives failures": 2}
    data, parity = 8, 4                                       # an 8+4 erasure code across 12 disks
    return {"raw per usable": round((data + parity) / data, 2), "survives failures": parity}


def collect(versions: list[str], referenced: set[str], keep_last: int = 2) -> list[str]:
    """Versions safe to delete: not among the newest `keep_last`, and not referenced by any release record
    still in force (a rollback target, an audit record)."""
    keep = set(versions[-keep_last:]) | referenced
    return [v for v in versions if v not in keep]


if __name__ == "__main__":
    for gbps, cached in ((1, False), (10, False), (10, True)):
        print(f"cold start, 8 GB, {gbps} Gb/s, cached {cached}:", cold_start(8, gbps, cached), "s")
    print("4 new nodes pull at once, store 10 Gb/s, nodes 10 Gb/s:", fan_out(4, 8, 10, 10), "s each")
    data = bytes(range(256)) * 64
    parts = chunks(data, 1024)
    manifest = [d for _, d in parts]
    first = download(manifest, [c for c, _ in parts], fail_at={9})
    second = download(manifest, [c for c, _ in parts], fail_at=set(), have=first["have"])
    print("first attempt:", first["complete"], len(first["have"]), "chunks | resumed:", second["complete"])
    print("durability:", durability("three copies"), durability("erasure 8+4"))
    versions = ["v1", "v2", "v3", "v4", "v5"]
    print("safe to delete:", collect(versions, referenced={"v2"}))
