"""Sovereign and air-gapped, continued: shutting down in order on the battery that is left, keeping clocks
agreed with no internet time, and the power the facility's contract leaves for growth. Figures are placeholders.

    python3 labs/ch16/gap.py
"""

from __future__ import annotations

# --- 9. An orderly shutdown on battery ----------------------------------------------------------------------------

SHUTDOWN = [  # step, minutes, IT kW drawn while the step runs
    ("refuse new questions, finish open streams", 2, 3.0),
    ("stop batch and the judge", 1, 2.2),
    ("checkpoint and stop the database", 4, 1.6),
    ("stop the object store and the registry", 2, 1.1),
    ("power off GPU servers", 2, 0.6),
    ("power off the other servers", 2, 0.3),
]


def battery_left_kwh(minutes_on_battery: float, battery_kwh: float = 2.0, kw: float = 3.0) -> float:
    return round(battery_kwh - kw * minutes_on_battery / 60, 3)


def completes(start_minute: float, battery_kwh: float = 2.0, full_kw: float = 3.0) -> bool:
    """The generator has failed; the shutdown starts `start_minute` into the outage, at full load until then."""
    left = battery_left_kwh(start_minute, battery_kwh, full_kw)
    for _, minutes, kw in SHUTDOWN:
        left -= kw * minutes / 60
        if left < 0:
            return False
    return True


def latest_start(battery_kwh: float = 2.0) -> int:
    m = 0
    while completes(m + 1, battery_kwh):
        m += 1
    return m


# --- 10. Clocks without the internet ------------------------------------------------------------------------------

def days_until_skew(limit_s: float, ppm_a: float = 20.0, ppm_b: float = -15.0) -> float:
    """Two servers' clocks drift apart at the sum of their errors in parts per million."""
    return round(limit_s / (abs(ppm_a - ppm_b) * 1e-6 * 86400), 1)


# --- 11. Headroom under the power contract -------------------------------------------------------------------------

def months_of_headroom(contract_kw: float = 8.0, it_kw: float = 3.0, pue: float = 1.6, add_kw_per_step: float = 1.2,
                       months_per_step: int = 4) -> dict:
    """The facility bills and limits by facility kW: IT load times PUE. Growth adds a GPU server every few months."""
    steps = 0
    while (it_kw + (steps + 1) * add_kw_per_step) * pue <= contract_kw:
        steps += 1
    return {"facility kW now": round(it_kw * pue, 2), "servers that fit": steps, "months": steps * months_per_step}


if __name__ == "__main__":
    print("latest start of an orderly shutdown, minute:", latest_start(), "| with half the battery:", latest_start(1.0))
    print("sum of steps:", sum(m for _, m, _ in SHUTDOWN), "min")
    print("days until clocks differ by 1 s:", days_until_skew(1), "| by 5 min:", days_until_skew(300))
    print("headroom:", months_of_headroom(), "| at PUE 1.4:", months_of_headroom(pue=1.4))
