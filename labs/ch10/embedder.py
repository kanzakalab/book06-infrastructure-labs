"""Pipelines, continued: the consumer that embeds changed chunks is fastest in batches, but a batch that waits
to fill delays every chunk in it. Rates are placeholders.

    python3 labs/ch10/embedder.py
"""

from __future__ import annotations


def embed(batch: int, arrivals_per_s: float = 40.0, fixed_ms: float = 25.0, per_chunk_ms: float = 1.5,
          max_wait_ms: float | None = None) -> dict:
    """The GPU embeds a batch in fixed plus per-chunk time. The consumer waits for `batch` chunks, or at most
    `max_wait_ms`, before sending. Returns throughput, whether it keeps up, and the delay a chunk sees."""
    fill_ms = batch / arrivals_per_s * 1000
    wait_ms = fill_ms if max_wait_ms is None else min(fill_ms, max_wait_ms)
    size = batch if max_wait_ms is None or fill_ms <= max_wait_ms else max(1, int(arrivals_per_s * max_wait_ms / 1000))
    work_ms = fixed_ms + per_chunk_ms * size
    capacity = size / work_ms * 1000
    return {"batch": size, "chunks/s capacity": round(capacity), "keeps up": capacity >= arrivals_per_s,
            "delay ms": round(wait_ms / 2 + work_ms)}


if __name__ == "__main__":
    for b in (1, 8, 64, 512):
        print(embed(b))
    print("512 with at most 200 ms wait:", embed(512, max_wait_ms=200))
    print("backfill, 2,000 chunks/s:", embed(512, arrivals_per_s=2000))
