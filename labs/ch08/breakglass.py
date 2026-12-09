"""Zero trust, continued: administrator access that is granted for a stated time, by a second person, and
expires by itself. Requests and times are placeholders.

    python3 labs/ch08/breakglass.py
"""

from __future__ import annotations


def grants(requests: list[dict], max_minutes: int = 120) -> list[dict]:
    """A request names who, why, for how long, and who approved. It is refused if self-approved, without a ticket,
    or longer than the maximum; otherwise it expires at start plus its minutes."""
    out = []
    for r in requests:
        problems = [p for p, bad in (("self-approved", r["approver"] == r["who"]), ("no ticket", not r.get("ticket")),
                                      ("too long", r["minutes"] > max_minutes)) if bad]
        out.append({"who": r["who"], "granted": not problems, "problems": problems,
                    "expires": r["start"] + r["minutes"] if not problems else None})
    return out


def active_at(minute: int, granted: list[dict], requests: list[dict]) -> list[str]:
    return [g["who"] for g, r in zip(granted, requests) if g["granted"] and r["start"] <= minute < g["expires"]]


REQUESTS = [
    {"who": "imran", "approver": "jasim", "ticket": "INC-41", "start": 0, "minutes": 60},
    {"who": "kolin", "approver": "kolin", "ticket": "INC-41", "start": 10, "minutes": 30},
    {"who": "jasim", "approver": "imran", "ticket": "", "start": 20, "minutes": 30},
    {"who": "imran", "approver": "jasim", "ticket": "CHG-7", "start": 100, "minutes": 480},
]

if __name__ == "__main__":
    g = grants(REQUESTS)
    for row in g:
        print(row)
    print("administrators at minute 30:", active_at(30, g, REQUESTS), "| at minute 90:", active_at(90, g, REQUESTS))
