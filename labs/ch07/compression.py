"""Streaming, continued: compression that waits to fill a buffer turns a stream into a wait.
Sizes and rates are placeholders.

    python3 labs/ch07/compression.py
"""

from __future__ import annotations


def first_bytes_s(buffer_bytes: int | None, bytes_per_token: int = 6, tokens_per_s: float = 28.0,
                  answer_tokens: int = 300, flush_each_event: bool = False) -> float:
    """Seconds until the browser receives its first bytes. A compressor that emits only when its buffer fills holds
    the first `buffer_bytes` of the answer, or all of it if the answer is shorter; flushing after each event sends
    every event at once, compressed a little less."""
    if buffer_bytes is None or flush_each_event:
        return round(1 / tokens_per_s, 2)
    held_tokens = min(answer_tokens, buffer_bytes / bytes_per_token)
    return round(held_tokens / tokens_per_s, 2)


if __name__ == "__main__":
    for label, kw in (("no compression", {"buffer_bytes": None}), ("buffer 1 KB", {"buffer_bytes": 1024}),
                      ("buffer 8 KB", {"buffer_bytes": 8192}), ("8 KB, flush each event", {"buffer_bytes": 8192, "flush_each_event": True})):
        print(f"{label}: first bytes after {first_bytes_s(**kw)} s")
