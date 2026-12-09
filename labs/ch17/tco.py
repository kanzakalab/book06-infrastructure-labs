"""Three-year total cost of ownership for GPU capacity: renting by the hour, reserving, bare-metal rental,
and owning, with staff, power, egress, idle capacity, and interruptions. Every price is a placeholder in
thousands of taka, for teaching.

    python3 labs/ch17/tco.py
"""

from __future__ import annotations

OPTIONS = {  # per GPU: upfront, monthly fixed, hourly when used, staff months per month for the fleet, in country
    "cloud on demand": {"upfront": 0, "monthly": 0, "hourly": 0.42, "staff": 0.15, "in country": False},
    "cloud reserved 3y": {"upfront": 0, "monthly": 180, "hourly": 0.0, "staff": 0.15, "in country": False},
    "budget provider": {"upfront": 0, "monthly": 110, "hourly": 0.0, "staff": 0.25, "in country": False},
    "bare metal, local": {"upfront": 0, "monthly": 140, "hourly": 0.0, "staff": 0.4, "in country": True},
    "own, colocated": {"upfront": 1315, "monthly": 32, "hourly": 0.0, "staff": 0.5, "in country": True},
}
STAFF_MONTH = 300            # thousand taka per engineer-month, loaded
EGRESS_PER_TB = 9            # thousand taka per TB leaving a cloud


def tco(option: str, gpus: int, busy_hours_per_month: float, egress_tb: float = 0, months: int = 36) -> int:
    """Upfront and monthly costs per GPU, hourly charges for busy hours, staff for the fleet, and egress
    for data leaving a cloud."""
    o = OPTIONS[option]
    compute = gpus * (o["upfront"] + months * (o["monthly"] + busy_hours_per_month * o["hourly"]))
    staff = months * o["staff"] * STAFF_MONTH * max(1, gpus / 4)
    egress = 0 if o["in country"] else months * egress_tb * EGRESS_PER_TB
    return round(compute + staff + egress)


def compare(gpus: int, busy: float, egress_tb: float = 0, sovereign: bool = False) -> dict[str, int]:
    return {k: tco(k, gpus, busy, egress_tb) for k, o in OPTIONS.items() if o["in country"] or not sovereign}


def cheapest(gpus: int, busy: float, egress_tb: float = 0, sovereign: bool = False) -> str:
    c = compare(gpus, busy, egress_tb, sovereign)
    return min(c, key=c.get)


def cost_per_busy_hour(option: str, gpus: int, busy: float) -> float:
    return round(tco(option, gpus, busy) / (gpus * busy * 36), 2)


def spot(job_hours: float, interrupt_per_hour: float, checkpoint_minutes: float, price_share: float = 0.35) -> dict:
    """Interruptible capacity: cheaper per hour, but each interruption loses work since the last
    checkpoint. Returns hours paid relative to on-demand for the same job."""
    lost_per_interrupt = checkpoint_minutes / 2 / 60
    expected_hours = job_hours * (1 + interrupt_per_hour * lost_per_interrupt)
    return {"hours": round(expected_hours, 2), "cost vs on demand": round(expected_hours * price_share / job_hours, 2)}


if __name__ == "__main__":
    for busy in (150, 400, 700):
        c = compare(4, busy)
        print(f"4 GPUs busy {busy} h/month:", c, "| cheapest:", min(c, key=c.get))
    print("sovereign, busy 230 h/month:", compare(4, 230, sovereign=True))
    print("with 3 TB/month leaving the cloud, busy 400:", cheapest(4, 400, egress_tb=3))
    print("cost per busy GPU-hour, owned, at 230 and 600 h/month:", cost_per_busy_hour("own, colocated", 4, 230),
          cost_per_busy_hour("own, colocated", 4, 600))
    for ck in (5, 60):
        print(f"spot job of 10 h, 0.3 interruptions/h, checkpoint every {ck} min:", spot(10, 0.3, ck))
