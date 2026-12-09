"""GPU platforms, continued: taking a sick GPU out before it fails a conversation, upgrading the GPU nodes
without losing the day's capacity, and starting multi-GPU jobs all at once or not at all.
Counters, times, and jobs are placeholders.

    python3 labs/ch15/fleet.py
"""

from __future__ import annotations

# --- 8. Health from counters ---------------------------------------------------------------------------------------

HISTORY = {  # gpu: corrected memory errors per day for a week, uncorrectable errors, and whether it later failed
    "g1-0": ([0, 0, 1, 0, 0, 0, 0], 0, False), "g1-1": ([2, 3, 9, 20, 41, 80, 150], 0, True),
    "g2-0": ([0, 1, 0, 0, 2, 0, 0], 0, False), "g2-1": ([0, 0, 0, 0, 0, 0, 0], 1, True),
    "spare": ([5, 6, 4, 7, 5, 6, 5], 0, False),
}


def flagged_on(corrected: list[int], uncorrectable: int, rising_days: int = 3, ceiling: int = 50) -> int | None:
    """Day on which a GPU is cordoned: on corrected errors above a ceiling, on corrected errors rising for
    `rising_days` days in a row, or on an uncorrectable error (reported on the last day). None if never."""
    run = 0
    for day, count in enumerate(corrected):
        run = run + 1 if day and count > corrected[day - 1] else 0
        if count > ceiling or run >= rising_days:
            return day
    return len(corrected) - 1 if uncorrectable else None


def score(history: dict = HISTORY, **rule) -> dict:
    out = {"caught on day": {}, "false alarms": [], "missed": []}
    for g, (c, u, failed) in history.items():
        day = flagged_on(c, u, **rule)
        if day is not None and failed:
            out["caught on day"][g] = day
        elif day is not None:
            out["false alarms"].append(g)
        elif failed:
            out["missed"].append(g)
    return out


# --- 9. Upgrading GPU nodes ----------------------------------------------------------------------------------------

def upgrade_plan(start_hour: int, nodes: int = 2, gpus_per_node: int = 2, minutes_per_node: int = 70,
                 demand_gpus=lambda h: 3 if 9 <= h < 18 else 1) -> dict:
    """Upgrade nodes one at a time from `start_hour`. While a node is out, its GPUs are unavailable.
    Returns the hours in which serving demand exceeds the GPUs left."""
    short, t = [], start_hour * 60
    for _ in range(nodes):
        for minute in range(t, t + minutes_per_node):
            h = (minute // 60) % 24
            if (nodes - 1) * gpus_per_node < demand_gpus(h) and h not in short:
                short.append(h)
        t += minutes_per_node
    return {"finished at": f"{(t // 60) % 24:02d}:{t % 60:02d}", "hours short": short}


# --- 10. Gang scheduling -------------------------------------------------------------------------------------------

def schedule(jobs: list[tuple[str, int, int]], gpus: int = 2, gang: bool = True, horizon: int = 600) -> dict:
    """Jobs (name, GPUs needed, minutes). Without gang scheduling, each pod of a job takes a GPU as soon as one is
    free and holds it while waiting for the job's other pods. With gang scheduling, a job starts only when all its
    GPUs are free together."""
    held: dict[str, int] = {}
    running: dict[str, int] = {}
    finished: dict[str, int] = {}
    free = gpus
    for minute in range(horizon):
        for name, end in list(running.items()):
            if end == minute:
                free += held.pop(name)
                finished[name] = minute
                del running[name]
        for name, need, length in jobs:
            if name in finished or name in running:
                continue
            if gang:
                if free >= need:
                    free -= need
                    held[name] = need
                    running[name] = minute + length
            elif name not in held:
                held[name] = 0
        if not gang:
            waiting = [(n, need) for n, need, _ in jobs if n not in running and n not in finished]
            while free and any(held[n] < need for n, need in waiting):
                for n, need in waiting:          # pods of different jobs are created together, one GPU each in turn
                    if free and held[n] < need:
                        held[n] += 1
                        free -= 1
            for n, need, length in jobs:
                if n in held and n not in running and n not in finished and held[n] == need:
                    running[n] = minute + length
        if not running and free == 0:
            return {"finished": finished, "deadlock at minute": minute, "holding": held}
    return {"finished": finished, "deadlock at minute": None}


JOBS = [("tuning-a", 2, 120), ("tuning-b", 2, 90)]

if __name__ == "__main__":
    print("default rule:", score())
    print("ceiling only:", score(rising_days=99))
    print("any corrected error above 3:", score(rising_days=99, ceiling=3))
    for h in (10, 1):
        print(f"upgrade from {h:02d}:00:", upgrade_plan(h))
    print("pods take GPUs one at a time:", schedule(JOBS, gang=False))
    print("gang scheduling:", schedule(JOBS))
