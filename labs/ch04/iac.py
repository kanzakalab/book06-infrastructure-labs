"""Infrastructure as code in miniature: desired state, a plan against current state, renames that
destroy, a lock on state, policy checks before apply, drift, and how long a rebuild from code takes.

    python3 labs/ch04/iac.py
"""

from __future__ import annotations

import heapq

DESIRED = {  # address -> settings, as the configuration declares them for one environment
    "network.main": {"egress": "none"},
    "cluster.main": {"cpu_nodes": 2, "gpu_nodes": 2, "gpu_taint": True},
    "database.main": {"encrypted": True, "deletion_protect": True},
    "storage.models": {"encrypted": True},
    "dns.internal": {"zone": "cage.internal"},
}


def plan(desired: dict, current: dict, moved: dict | None = None) -> dict:
    """Compare declarations with what exists. `moved` maps old addresses to new ones."""
    moved = moved or {}
    current = {moved.get(k, k): v for k, v in current.items()}
    return {"create": sorted(k for k in desired if k not in current),
            "update": sorted(k for k in desired if k in current and current[k] != desired[k]),
            "destroy": sorted(k for k in current if k not in desired)}


def renamed() -> tuple[dict, dict]:
    """Someone renames `db.main` to `database.main` in the code. What exists is still called `db.main`."""
    current = {k: v for k, v in DESIRED.items() if k != "database.main"}
    current["db.main"] = dict(DESIRED["database.main"])
    return current, {"db.main": "database.main"}


class State:
    """A shared state file with a lock, as a remote backend provides."""

    def __init__(self):
        self.holder = None

    def lock(self, who: str) -> bool:
        if self.holder is None:
            self.holder = who
            return True
        return False

    def unlock(self, who: str) -> None:
        if self.holder == who:
            self.holder = None


POLICIES = [
    ("no route to the internet in nilgiri", lambda env, d: env != "nilgiri" or d.get("network.main", {}).get("egress") == "none"),
    ("databases encrypted and protected", lambda env, d: all(v.get("encrypted") and v.get("deletion_protect")
                                                              for k, v in d.items() if k.startswith(("database", "db")))),
    ("storage encrypted", lambda env, d: all(v.get("encrypted") for k, v in d.items() if k.startswith("storage"))),
    ("gpu nodes tainted", lambda env, d: all(v.get("gpu_taint") for k, v in d.items() if k.startswith("cluster") and v.get("gpu_nodes"))),
]


def policy(env: str, desired: dict) -> list[str]:
    return [name for name, ok in POLICIES if not ok(env, desired)]


def drift(desired: dict, observed: dict) -> list[str]:
    """Settings changed by hand since the last apply."""
    return sorted(f"{k}.{s}" for k, v in desired.items() for s in v if observed.get(k, {}).get(s) != v[s])


STEPS = {  # resource: (minutes to create, depends on)
    "network": (4, []), "dns": (2, ["network"]), "cluster control plane": (12, ["network"]),
    "cpu nodes": (8, ["cluster control plane"]), "gpu nodes": (14, ["cluster control plane"]),
    "gpu drivers": (10, ["gpu nodes"]), "storage": (6, ["network"]), "database": (15, ["network", "storage"]),
    "platform services": (9, ["cpu nodes", "dns"]), "model cache warm": (12, ["gpu drivers", "storage"]),
    "policydesk": (6, ["platform services", "database", "model cache warm"]),
}


def rebuild_minutes(parallel: bool) -> int:
    """Total time to create everything in dependency order, in parallel where dependencies allow, or one by one."""
    if not parallel:
        return sum(m for m, _ in STEPS.values())
    done: dict[str, int] = {}
    pending = dict(STEPS)
    while pending:
        for name, (m, deps) in list(pending.items()):
            if all(d in done for d in deps):
                done[name] = max([done[d] for d in deps], default=0) + m
                del pending[name]
    return max(done.values())


if __name__ == "__main__":
    print("fresh environment:", plan(DESIRED, {}))
    current, moves = renamed()
    print("rename without a moved block:", plan(DESIRED, current))
    print("rename with a moved block:", plan(DESIRED, current, moves))
    s = State()
    print("two applies at once:", s.lock("imran"), s.lock("ci"))
    bad = {**DESIRED, "network.main": {"egress": "all"}, "database.main": {"encrypted": True, "deletion_protect": False}}
    print("policy, nilgiri, a careless change:", policy("nilgiri", bad))
    print("policy, nilgiri, as declared:", policy("nilgiri", DESIRED))
    observed = {k: dict(v) for k, v in DESIRED.items()}
    observed["cluster.main"]["gpu_taint"] = False
    print("drift:", drift(DESIRED, observed))
    print("rebuild minutes, one by one:", rebuild_minutes(False), "| in parallel:", rebuild_minutes(True))
