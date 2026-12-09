"""Terraform, continued: bringing hand-made resources under code, and splitting state so that a plan
touches only what it means to. Inventories and timings are placeholders.

    python3 labs/ch04/estate.py
"""

from __future__ import annotations

# --- 7. What exists against what the code knows ---------------------------------------------------------------

INVENTORY = {  # what a scan of the cage found, by address and the id the provider gives it
    "network.cage": "net-01", "network.storage": "net-02", "firewall.edge": "fw-01", "dns.internal": "dns-01",
    "server.g1": "srv-11", "server.g2": "srv-12", "server.c1": "srv-21", "server.c2": "srv-22",
    "storage.models": "vol-31", "database.main": "db-41", "bucket.backups-test": "bkt-99",
}
STATE = {  # what Terraform's state records
    "network.cage": "net-01", "server.g1": "srv-11", "server.g2": "srv-12", "server.c1": "srv-21",
    "server.c2": "srv-22", "storage.models": "vol-30", "database.main": "db-41", "dns.old": "dns-00",
}


def reconcile(inventory: dict = INVENTORY, state: dict = STATE) -> dict[str, list[str]]:
    """Unmanaged: exists but no code. Orphaned: in state but gone. Mismatched: same address, different id."""
    return {
        "unmanaged": sorted(k for k in inventory if k not in state),
        "orphaned": sorted(k for k in state if k not in inventory),
        "mismatched": sorted(k for k in state if k in inventory and state[k] != inventory[k]),
    }


def import_blocks(unmanaged: list[str], inventory: dict = INVENTORY, keep=lambda a: "-test" not in a) -> list[str]:
    """Write an import block for each unmanaged resource worth keeping; the rest are listed for deletion."""
    return [f'import {{ to = {a}  id = "{inventory[a]}" }}' for a in unmanaged if keep(a)]


# --- 8. Splitting state -----------------------------------------------------------------------------------------

LAYERS = {"network": 14, "cluster": 22, "data": 9, "platform": 31}   # resources in each layer
REFRESH_S = 1.5                                                       # seconds to refresh one resource


def plan_cost(layer: str, split: bool) -> dict:
    """What a plan for a change in one layer refreshes, and what it puts at risk."""
    n = LAYERS[layer] if split else sum(LAYERS.values())
    return {"resources refreshed": n, "plan seconds": round(n * REFRESH_S), "in blast radius": n}


def lock_wait(changes: list[tuple[int, str, int]], split: bool) -> int:
    """Total minutes people wait for the state lock. Each change is (start minute, layer, minutes it holds the lock)."""
    free: dict[str, int] = {}
    waited = 0
    for start, layer, hold in sorted(changes):
        key = layer if split else "all"
        begin = max(start, free.get(key, 0))
        waited += begin - start
        free[key] = begin + hold
    return waited


DAY = [(0, "platform", 20), (5, "network", 15), (10, "data", 25), (12, "platform", 10), (30, "cluster", 20)]

if __name__ == "__main__":
    r = reconcile()
    print(r)
    print(*import_blocks(r["unmanaged"]), sep="\n")
    print("one state:", plan_cost("data", False), "split:", plan_cost("data", True))
    print("minutes waiting for the lock: one state", lock_wait(DAY, False), "split", lock_wait(DAY, True))
