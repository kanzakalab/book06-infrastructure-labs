"""Object storage, continued: months until the store is full, with and without the retention rule.
Sizes and rates are placeholders.

    python3 labs/ch11/forecast.py
"""

from __future__ import annotations


def months_to_full(capacity_tb: float = 12.0, used_tb: float = 3.1, growth_tb_month: float = 0.45,
                   reclaimed_tb_month: float = 0.0, alert_share: float = 0.8) -> dict:
    """Net growth fills the store; the alert should fire with lead time left to buy disks."""
    net = growth_tb_month - reclaimed_tb_month
    if net <= 0:
        return {"months to full": None, "months to alert": None}
    return {"months to full": round((capacity_tb - used_tb) / net, 1),
            "months to alert": round((capacity_tb * alert_share - used_tb) / net, 1)}


if __name__ == "__main__":
    print("no retention:", months_to_full(), "| retention reclaiming 0.3 TB/month:", months_to_full(reclaimed_tb_month=0.3))
