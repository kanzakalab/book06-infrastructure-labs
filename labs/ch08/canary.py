"""Zero trust, continued: a request that must always be refused, sent every hour, so that a wall that has
fallen is noticed within the hour. Policies are placeholders.

    python3 labs/ch08/canary.py
"""

from __future__ import annotations


def run(hours: int, allowlist_by_hour: list[set[str]], forbidden: str = "canary.example") -> dict:
    """Each hour the canary job tries to reach a forbidden host from the agent's namespace. If it gets through,
    the alarm fires that hour."""
    for h in range(hours):
        reachable = forbidden in allowlist_by_hour[h] or "*" in allowlist_by_hour[h]
        if reachable:
            return {"wall fell at hour": next(i for i, a in enumerate(allowlist_by_hour) if "*" in a or forbidden in a),
                    "alarm at hour": h}
    return {"wall fell at hour": None, "alarm at hour": None}


GOOD = {"fee-api.nilgiri.internal", "circulars.nilgiri.internal"}
DAY = [GOOD] * 14 + [GOOD | {"*"}] * 10      # at hour 14 a debugging change opened egress and was not reverted

if __name__ == "__main__":
    print("hourly canary:", run(24, DAY))
    print("no regression:", run(24, [GOOD] * 24))
