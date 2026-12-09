"""Capstone, continued: the operational checks this year added beside the release gate, the year's error
budget, and whether every alert has an owner and a runbook. Figures are placeholders.

    python3 labs/ch18/operations.py
"""

from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from ch02.supply import exposure_days  # noqa: E402
from ch03.resilience import NODES, spread, worst_case  # noqa: E402
from ch08.credentials import EVENTS, chain, verify  # noqa: E402
from ch09.retrieval import hours_to_full  # noqa: E402
from ch12.resilience import KEYS, clean_points, readable_after  # noqa: E402
from ch13.serving import load_test  # noqa: E402
from ch14.judge import agreement  # noqa: E402
from ch16.gap import latest_start  # noqa: E402

# --- 7. Operational checks ---------------------------------------------------------------------------------------

RECABLED = {**NODES, "c2": {"feed": "B", "gpu": False}}
KEYS_FIXED = {**KEYS, "store-key": {"dhaka-hsm", "chattogram-hsm"}}


def operational() -> list[tuple[str, bool]]:
    """Checks on how the system is run, beside the gate's checks on what is released."""
    log = chain(EVENTS)
    return [
        ("a patched base reaches every service within a week", max(exposure_days(3, 7, True).values()) <= 7),
        ("every service survives losing a power feed", min(worst_case(spread("feed", RECABLED), RECABLED)["one feed lost"].values()) >= 1),
        ("audit log chain verifies against the bank's anchor", verify(log, log[-1]["hash"]) == "ok"),
        ("replication slot capped below free disk", hours_to_full(300, 22, 120)["primary disk full after h"] is None),
        ("a clean locked backup survives a 9-day dwell", bool(clean_points(60, 9, 30, True))),
        ("every backup readable without Dhaka", all(readable_after("dhaka", keys=KEYS_FIXED).values())),
        ("open-loop load test p99 under 2 s without a stall", load_test("open", stall_s=0)["p99 s"] < 2),
        ("judge agrees with reviewers, kappa at least 0.7", agreement(21, 7, 4, 168)["kappa"] >= 0.7),
        ("orderly shutdown fits the measured battery", latest_start(1.6) >= 5),
    ]


# --- 8. The year's error budget ----------------------------------------------------------------------------------

INCIDENTS = [  # month, minutes of service lost during banking hours, cause
    ("Jan", 18, "mirror stopped"), ("Feb", 41, "prompt 2.5 in Bangla"), ("Feb", 22, "opening burst"),
    ("Apr", 34, "spare GPU without weights"), ("May", 25, "gateway pause unseen"), ("Jul", 51, "cooling failure, load shed"),
]


def budget(slo: float = 0.995, banking_hours_per_month: float = 26 * 8, months: int = 12) -> dict:
    """Minutes of banking-hours downtime the objective allows in a year, what was used, and what is left."""
    allowed = (1 - slo) * banking_hours_per_month * 60 * months
    used = sum(m for _, m, _ in INCIDENTS)
    return {"allowed min": round(allowed), "used min": used, "left min": round(allowed - used),
            "availability": round(1 - used / (banking_hours_per_month * 60 * months), 4)}


def burn_rate(minutes: float, window_h: float, slo: float = 0.995) -> float:
    """How fast a window's downtime spends the budget: 1.0 spends it exactly over the year."""
    return round((minutes / (window_h * 60)) / (1 - slo), 1)


# --- 9. Alerts with owners --------------------------------------------------------------------------------------

ALERTS = {"stream cut rate", "mirror stale", "issuer down", "gpu error trend", "battery below shutdown need",
          "slot retained bytes", "time offset", "store bandwidth for serving", "judge kappa falling"}
RUNBOOKS = {"stream cut rate": "platform", "mirror stale": "platform", "issuer down": "security",
            "gpu error trend": "platform", "battery below shutdown need": "facility liaison",
            "slot retained bytes": "data", "time offset": "platform", "old disk alarm": "data"}


def coverage(alerts=ALERTS, runbooks=RUNBOOKS) -> dict[str, list[str]]:
    return {"alerts without a runbook": sorted(alerts - runbooks.keys()),
            "runbooks for no alert": sorted(runbooks.keys() - alerts)}


if __name__ == "__main__":
    for name, ok in operational():
        print(f"  {'pass' if ok else 'FAIL'}  {name}")
    print(budget())
    print("burn rate of a 51-minute outage in one banking day:", burn_rate(51, 8))
    print(coverage())
