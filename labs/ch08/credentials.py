"""Zero trust, continued: how long a leaked credential stays useful, by its lifetime, and an audit log whose
entries cannot be changed or removed unnoticed. Lifetimes and detection times are placeholders.

    python3 labs/ch08/credentials.py
"""

from __future__ import annotations

import hashlib
import json

# --- 9. Short-lived credentials ----------------------------------------------------------------------------------

def exposure_hours(lifetime_h: float, detect_h: float, steps: int = 10000) -> float:
    """Average hours a leaked credential remains usable. The leak happens at a uniformly random point of its life;
    it stops working at expiry or when the leak is detected and the credential revoked, whichever comes first."""
    total = sum(min(lifetime_h * (1 - (i + 0.5) / steps), detect_h) for i in range(steps))
    return round(total / steps, 1)


def grace_minutes(lifetime_min: float, refresh_at: float = 0.5) -> float:
    """If the token issuer fails just after a refresh, how long pods keep working: the life left after refreshing
    at `refresh_at` of the lifetime, in the worst case just before the next refresh."""
    return round(lifetime_min * (1 - refresh_at), 1)


# --- 10. A log that shows tampering ------------------------------------------------------------------------------

def chain(entries: list[dict]) -> list[dict]:
    """Each record carries the hash of the previous record, so changing or removing one breaks every later link."""
    out, prev = [], "0" * 64
    for e in entries:
        body = json.dumps(e, sort_keys=True)
        h = hashlib.sha256((prev + body).encode()).hexdigest()
        out.append({"entry": e, "prev": prev, "hash": h})
        prev = h
    return out


def verify(log: list[dict], anchor: str | None = None) -> str:
    """'ok', or the first record that does not link. With an anchor (the head hash sent to the bank each night),
    removing records from the end is also detected."""
    prev = "0" * 64
    for i, r in enumerate(log):
        h = hashlib.sha256((prev + json.dumps(r["entry"], sort_keys=True)).encode()).hexdigest()
        if r["prev"] != prev or r["hash"] != h:
            return f"broken at record {i}"
        prev = h
    if anchor is not None and anchor not in {r["hash"] for r in log}:
        return "anchored head missing: records removed from the end"
    return "ok"


EVENTS = [{"minute": m, "tool": t, "dest": d, "decision": x} for m, t, d, x in (
    (3, "fee lookup", "fee-api.nilgiri.internal", "allow"), (9, "web fetch", "public.example", "deny"),
    (14, "circulars", "circulars.nilgiri.internal", "allow"), (20, "web fetch", "paste.example", "deny"))]

if __name__ == "__main__":
    for label, life in (("static key, 90 days", 90 * 24), ("daily key", 24), ("workload token, 1 h", 1)):
        print(f"{label}: usable {exposure_hours(life, 72)} h after a leak")
    print("grace if the issuer fails, 60-minute tokens:", grace_minutes(60), "min")
    log = chain(EVENTS)
    anchor = log[-1]["hash"]
    edited = [dict(r) for r in log]
    edited[1] = {**edited[1], "entry": {**edited[1]["entry"], "decision": "allow"}}
    print(verify(log, anchor), "|", verify(edited, anchor), "|", verify(log[:-1]), "|", verify(log[:-1], anchor))
