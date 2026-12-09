"""Containers, continued: a build is reproducible when the same inputs give the same digest, which is how a
second builder can confirm the first. Files and times are placeholders.

    python3 labs/ch02/reproducible.py
"""

from __future__ import annotations

import hashlib
import json


def build(files: dict[str, str], built_at: int, normalise: bool, order: list[str] | None = None) -> str:
    """The image digest is a hash over each file's name, content, and recorded modification time, in the order the
    builder wrote them. A normalised build fixes every time to the source commit's time and sorts the files."""
    names = sorted(files) if normalise else (order or list(files))
    entries = [{"name": n, "content": files[n], "mtime": 0 if normalise else built_at} for n in names]
    return hashlib.sha256(json.dumps(entries).encode()).hexdigest()[:16]


SOURCE = {"app/server.py": "serve()", "app/prompts.json": "{}", "requirements.lock": "engine==1.0 --hash=..."}

if __name__ == "__main__":
    a = build(SOURCE, 1000, False)
    b = build(SOURCE, 2000, False, order=["requirements.lock", "app/server.py", "app/prompts.json"])
    c, d = build(SOURCE, 1000, True), build(SOURCE, 2000, True)
    print("ordinary builds agree:", a == b, "| normalised builds agree:", c == d)
