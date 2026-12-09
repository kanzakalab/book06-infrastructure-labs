"""AI workloads, continued: scaling the model servers to zero at night, and what the first question of the
morning pays for it. Times and prices are placeholders.

    python3 labs/ch01/idle.py
"""

from __future__ import annotations


def night(policy: str, idle_hours: float = 13.0, gpus: int = 4, gpu_kw: float = 0.09, taka_per_kwh: float = 12.0,
          cold_start_s: float = 98.0, warm_floor: int = 1) -> dict:
    """'always on': every model server stays loaded. 'zero': all are stopped after the last question and the first
    question of the morning waits for a cold start. 'floor': one stays warm and the rest stop."""
    stopped = {"always on": 0, "zero": gpus, "floor": gpus - warm_floor}[policy]
    saved_taka_month = round(stopped * gpu_kw * idle_hours * 30 * taka_per_kwh)
    first_wait = cold_start_s if policy == "zero" else 0.0
    return {"policy": policy, "GPUs stopped": stopped, "taka saved a month": saved_taka_month,
            "first question waits s": first_wait}


def owned_vs_rented_saving(stopped_gpus: int, idle_hours: float = 13.0, rented_per_gpu_hour: float = 0.42 * 1000) -> dict:
    """Stopping a GPU saves its idle power when owned, and its whole hourly price when rented by the hour."""
    return {"owned, taka a month": night("floor")["taka saved a month"],
            "rented by the hour, taka a month": round(stopped_gpus * idle_hours * 30 * rented_per_gpu_hour)}


if __name__ == "__main__":
    for p in ("always on", "zero", "floor"):
        print(night(p))
    print(owned_vs_rented_saving(3))
