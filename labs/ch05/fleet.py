"""GitOps, continued: generating one application per environment from a template, reporting the versions
that differ between environments, and what happens when the repository the agent reads is unreachable.
Versions, intervals, and outages are placeholders.

    python3 labs/ch05/fleet.py
"""

from __future__ import annotations

# --- 7. One template, many environments ----------------------------------------------------------------------

TEMPLATE = {"replicas": 2, "gpu": 1, "log level": "info", "prompt pointer": "stable"}
ENVIRONMENTS = {  # environment: only what differs from the template
    "dev": {"replicas": 1, "log level": "debug", "prompt pointer": "latest"},
    "staging": {"replicas": 1},
    "nilgiri": {"replicas": 4},
    "bench": {"replicas": 1},
}
RUNNING = {  # environment: service -> version
    "dev": {"model-server": "6.3.0", "api": "6.4.1", "retrieval": "6.2.0"},
    "staging": {"model-server": "6.3.0", "api": "6.4.0", "retrieval": "6.2.0"},
    "nilgiri": {"model-server": "6.2.1", "api": "6.4.0", "retrieval": "6.2.0"},
    "bench": {"model-server": "6.1.0", "api": "6.3.2", "retrieval": "6.2.0"},
}


def generate(template: dict = TEMPLATE, envs: dict = ENVIRONMENTS) -> dict[str, dict]:
    return {env: {**template, **over} for env, over in envs.items()}


def skew(running: dict = RUNNING, reference: str = "staging") -> dict[str, list[str]]:
    """For each environment, the services whose version differs from the reference environment's."""
    ref = running[reference]
    return {env: sorted(s for s, v in svcs.items() if v != ref[s]) for env, svcs in running.items() if env != reference}


def minors_behind(running: dict = RUNNING, reference: str = "staging") -> dict[str, int]:
    def minor(v: str) -> int:
        major, mnr, _ = map(int, v.split("."))
        return major * 100 + mnr
    return {env: max(minor(running[reference][s]) - minor(v) for s, v in svcs.items())
            for env, svcs in running.items() if env != reference}


# --- 8. When the repository is unreachable -------------------------------------------------------------------

def merge_to_running(merges: list[int], poll: int = 3, mirror_every: int = 5, outage: tuple[int, int] = (0, 0),
                     apply: int = 2) -> list[int]:
    """Minutes from each merge (outside) to its change running in the cage. The cage's mirror copies the repository
    every `mirror_every` minutes except during the outage; the agent polls the mirror every `poll` minutes."""
    out = []
    for m in merges:
        t = m + 1
        while t % mirror_every or outage[0] <= t < outage[1]:
            t += 1
        while t % poll:
            t += 1
        out.append(t + apply - m)
    return out


def stale_alarm(outage: tuple[int, int], mirror_every: int = 5, threshold: int = 30) -> int | None:
    """Minute at which 'the mirror has not synced for `threshold` minutes' fires, or None."""
    last = outage[0] - (outage[0] % mirror_every)
    fire = last + threshold
    return fire if fire < outage[1] else None


if __name__ == "__main__":
    print(generate()["nilgiri"])
    print("differs from staging:", skew())
    print("minor versions behind staging:", minors_behind())
    print("normal:", merge_to_running([1, 14, 40]), "mirror down 10-100:", merge_to_running([1, 14, 40], outage=(10, 100)))
    print("stale alarm at minute:", stale_alarm((10, 100)), "short outage:", stale_alarm((10, 25)))
