"""Containers, continued: how long a patched base takes to reach every running image, and how long a
fleet of nodes takes to pull an image from the registry in the cage. Cadences and bandwidths are placeholders.

    python3 labs/ch02/supply.py
"""

from __future__ import annotations

# --- 5. A patch travels down the base-image tree -----------------------------------------------------------

SERVICES = {  # service: (base image, days between its own releases, minutes its pipeline takes)
    "model-server": ("gpu-runtime", 14, 40),
    "embedder": ("gpu-runtime", 30, 35),
    "api": ("cpu-runtime", 3, 12),
    "ingest-worker": ("cpu-runtime", 21, 10),
    "release-gate": ("cpu-runtime", 60, 8),
    "evaluation": ("build", 7, 25),
}


def exposure_days(advisory_day: float, base_rebuild_every: int, rebuild_on_base_change: bool) -> dict:
    """Days from an advisory until each service runs a patched image.

    The base is rebuilt on its weekly schedule (or the same day if rebuilt on advisory, every=0). A service
    picks up the new base at its next own release, unless a bot rebuilds it whenever its base changes."""
    base_ready = advisory_day if base_rebuild_every == 0 else (advisory_day // base_rebuild_every + 1) * base_rebuild_every
    out = {}
    for name, (_, every, minutes) in SERVICES.items():
        picked_up = base_ready if rebuild_on_base_change else (base_ready // every + 1) * every
        out[name] = round(picked_up + minutes / 1440 - advisory_day, 2)
    return out


def worst(d: dict) -> tuple[str, float]:
    name = max(d, key=d.get)
    return name, d[name]


# --- 6. Pulling the image onto every node ------------------------------------------------------------------

LAYERS_MB = {"gpu runtime base": 700, "python dependencies": 450, "application code": 40}


def pull_minutes(nodes: int, registry_gbit: float, node_gbit: float, cached: tuple[str, ...] = ()) -> float:
    """All nodes pull at once. The registry's link is shared; each node is also limited by its own link."""
    mb = sum(v for k, v in LAYERS_MB.items() if k not in cached)
    per_node_mb_s = min(registry_gbit * 125 / nodes, node_gbit * 125)
    return round(mb / per_node_mb_s / 60, 2)


def rollout_pull(nodes: int, registry_gbit: float, node_gbit: float, cached=(), max_parallel: int | None = None) -> float:
    """A rollout that pulls in waves of at most max_parallel nodes."""
    wave = nodes if max_parallel is None else max_parallel
    waves = -(-nodes // wave)
    return round(waves * pull_minutes(wave, registry_gbit, node_gbit, cached), 2)


if __name__ == "__main__":
    for label, args in (("weekly base, release cadence", (3, 7, False)), ("weekly base, rebuild bot", (3, 7, True)),
                        ("base on advisory, rebuild bot", (3, 0, True))):
        d = exposure_days(*args)
        print(f"{label}: worst {worst(d)}; all {d}")
    print("rollout to 10 nodes, 1 Gbit registry, 2 at a time:", rollout_pull(10, 1, 10, max_parallel=2), "min")
    print("10 nodes, 1 Gbit registry:", pull_minutes(10, 1, 10), "min;",
          "10 Gbit:", pull_minutes(10, 10, 10), "min;",
          "base cached:", pull_minutes(10, 1, 10, ("gpu runtime base",)), "min")
