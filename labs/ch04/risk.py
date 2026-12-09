"""Terraform, continued: reading a plan for the changes a reviewer must not miss, ranked so that the dangerous
lines come first. Plans and rules are placeholders.

    python3 labs/ch04/risk.py
"""

from __future__ import annotations

STATEFUL = ("database.", "storage.", "bucket.", "volume.")


def risk(action: str, address: str, attrs: dict | None = None) -> tuple[int, str]:
    """Score a planned action: destroying or replacing state is worst; opening access is next; the rest is routine."""
    attrs = attrs or {}
    if action in ("delete", "replace") and address.startswith(STATEFUL):
        return 3, "destroys data"
    if attrs.get("ingress") == "0.0.0.0/0" or attrs.get("public") is True:
        return 2, "opens access"
    if action in ("delete", "replace"):
        return 1, "recreates a resource"
    return 0, "routine"


def review(plan: list[tuple[str, str, dict]]) -> list[tuple[int, str, str, str]]:
    rows = [(*risk(a, addr, at), a, addr) for a, addr, at in plan]
    return sorted(rows, key=lambda r: -r[0])


PLAN = [("update", "server.c1", {"tags": "x"}), ("update", "dns.internal", {}),
        ("replace", "database.main", {"engine_version": "16"}), ("update", "firewall.edge", {"ingress": "0.0.0.0/0"}),
        ("replace", "server.g2", {}), ("create", "server.c3", {})] + [("update", f"dns.record-{i}", {}) for i in range(30)]

if __name__ == "__main__":
    rows = review(PLAN)
    print(len(PLAN), "changes; first three:", rows[:3])
    print("needs a second reviewer:", any(r[0] >= 2 for r in rows))
