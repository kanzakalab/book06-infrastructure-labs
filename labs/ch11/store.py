"""Object storage, continued: finding silent corruption before a second copy fails, uploading large files in
parallel parts, and keeping the store's bandwidth for cold starts when batch jobs read at the same time.
Rates and sizes are placeholders.

    python3 labs/ch11/store.py
"""

from __future__ import annotations

import random

# --- 10. Scrubbing ----------------------------------------------------------------------------------------------

def unrecoverable(objects: int = 20000, months: int = 36, corrupt_per_month: float = 0.0005,
                  scrub_every: int | None = None, seed: int = 111) -> int:
    """Objects kept as two copies. Each copy silently corrupts with a small chance each month. A scrub reads every
    copy, checks its checksum, and repairs a bad copy from the good one. An object is lost when both copies are bad
    before a scrub finds the first."""
    rng = random.Random(seed)
    bad = [[False, False] for _ in range(objects)]
    lost = set()
    for m in range(1, months + 1):
        for i, copies in enumerate(bad):
            for c in (0, 1):
                if rng.random() < corrupt_per_month:
                    copies[c] = True
            if all(copies):
                lost.add(i)
        if scrub_every and m % scrub_every == 0:
            for i, copies in enumerate(bad):
                if i not in lost:
                    copies[0] = copies[1] = False
    return len(lost)


# --- 11. Parallel parts -----------------------------------------------------------------------------------------

def upload_seconds(size_mb: float, part_mb: float, parallel: int, link_mb_s: float = 1100,
                   stream_mb_s: float = 180, overhead_s: float = 0.05) -> float:
    """A file uploaded in parts. One stream is limited to `stream_mb_s`; parallel streams share the link; each part
    pays a request overhead."""
    parts = -(-size_mb // part_mb)
    rate = min(parallel * stream_mb_s, link_mb_s)
    rounds = -(-parts // parallel)
    return round(size_mb / rate + rounds * overhead_s, 1)


# --- 12. Bandwidth for the cold start ---------------------------------------------------------------------------

def cold_start_s(weights_gb: float = 8, store_gb_s: float = 0.5, batch_readers: int = 0,
                 reserved_share: float | None = None) -> float:
    """Seconds for a model server to read its weights while `batch_readers` jobs read datasets. Without a reservation
    every reader gets an equal share; with one, serving reads get `reserved_share` of the store's bandwidth."""
    if reserved_share is None:
        share = store_gb_s / (1 + batch_readers)
    else:
        share = store_gb_s * (reserved_share if batch_readers else 1)
    return round(weights_gb / share, 1)


if __name__ == "__main__":
    for s in (None, 12, 1):
        print("scrub every", s, "months: lost", unrecoverable(scrub_every=s))
    for part, par in ((8000, 1), (64, 1), (64, 8), (16, 8)):
        print(f"8 GB in {part} MB parts x{par}: {upload_seconds(8000, part, par)} s")
    print("cold start alone", cold_start_s(), "with 7 batch readers", cold_start_s(batch_readers=7),
          "reserved 60%", cold_start_s(batch_readers=7, reserved_share=0.6))
