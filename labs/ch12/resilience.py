"""Recovery, continued: backups an attacker with administrator rights cannot delete, when to stop waiting and
fail over, and whether each backup can be decrypted at the site that survives. Times are placeholders.

    python3 labs/ch12/resilience.py
"""

from __future__ import annotations

import random

# --- 9. Immutable backups and dwell time --------------------------------------------------------------------------

def clean_points(attack_day: int, dwell_days: int, retention_days: int, locked: bool, nightly_from: int = 0) -> list[int]:
    """Nightly recovery points. The attacker gets in `dwell_days` before acting, so points from then on are already
    tainted. On attack day they delete every backup they can: all of them unless the store is locked, in which case
    points younger than the retention lock survive. Returns the clean, surviving points."""
    points = [d for d in range(nightly_from, attack_day) if d >= attack_day - retention_days]
    if not locked:
        return []
    return [d for d in points if d < attack_day - dwell_days]


# --- 10. When to declare ---------------------------------------------------------------------------------------

def expected_downtime(wait_min: int, failover_min: int = 133, failback_min: int = 45, outages: int = 4000,
                      rto_min: int = 240, seed: int = 122) -> dict:
    """Dhaka outages of varying length. Wait `wait_min` for Dhaka; if it is still down, fail over to Chattogram,
    which takes `failover_min`, and later fail back, which costs `failback_min` of planned downtime. Failing over
    cannot finish sooner than Dhaka would have returned by itself, but the failback is paid either way."""
    rng = random.Random(seed)
    total, over = 0.0, 0
    for _ in range(outages):
        r = rng.random()
        length = rng.uniform(1, 20) if r < 0.7 else rng.uniform(30, 180) if r < 0.95 else rng.uniform(600, 3000)
        down = length if length <= wait_min else min(length, wait_min + failover_min)
        total += down + (failback_min if length > wait_min else 0)
        over += down > rto_min
    return {"mean min": round(total / outages, 1), "outages over the objective": over}


# --- 11. Can the surviving site read its backups? ----------------------------------------------------------------

BACKUPS = {  # backup: (where its copy is kept, the key that decrypts it)
    "database": ("chattogram", "db-backup-key"), "documents": ("chattogram", "store-key"),
    "index snapshots": ("chattogram", "store-key"), "git mirror": ("chattogram", "repo-key"),
    "audit log": ("chattogram", "audit-key"),
}
KEYS = {"db-backup-key": {"dhaka-hsm", "chattogram-hsm"}, "store-key": {"dhaka-hsm"},
        "repo-key": {"dhaka-hsm", "offline-safe"}, "audit-key": {"dhaka-hsm", "bank"}}


def readable_after(lost_site: str, backups: dict = BACKUPS, keys: dict = KEYS) -> dict[str, bool]:
    """A backup is readable if its copy survives and at least one holder of its key is not at the lost site."""
    out = {}
    for name, (where, key) in backups.items():
        holders = {h for h in keys[key] if not h.startswith(lost_site)}
        out[name] = not where.startswith(lost_site) and bool(holders)
    return out


if __name__ == "__main__":
    for locked in (False, True):
        print(f"locked={locked}: clean points", clean_points(60, 9, 30, locked)[-3:], "of", len(clean_points(60, 9, 30, locked)))
    print("retention shorter than dwell:", clean_points(60, 9, 7, True))
    for w in (0, 10, 20, 30, 60, 240):
        print(f"wait {w} min:", expected_downtime(w))
    print("Dhaka lost:", readable_after("dhaka"))
