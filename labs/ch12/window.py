"""Recovery, continued: whether the night's copy to Chattogram fits the link between the sites.
Sizes and rates are placeholders.

    python3 labs/ch12/window.py
"""

from __future__ import annotations


def copy_hours(link_mbit: float, full_gb: float = 900.0, changed_share: float = 0.02, incremental: bool = True,
               share_of_link: float = 0.7) -> dict:
    """Hours to copy the night's backup, full or changes only, using a share of the link; the window is
    from eleven at night to six in the morning."""
    gb = full_gb * (changed_share if incremental else 1)
    hours = gb * 8 * 1000 / (link_mbit * share_of_link) / 3600
    return {"gb": round(gb, 1), "hours": round(hours, 1), "fits the window": hours <= 7}


def reseed_days(link_mbit: float, full_gb: float = 900.0, share_of_link: float = 0.7) -> float:
    """Days to send a full copy over the link at night only, as when a new site is first filled."""
    return round(copy_hours(link_mbit, full_gb, incremental=False, share_of_link=share_of_link)["hours"] / 7, 1)


if __name__ == "__main__":
    for mbit in (100, 1000):
        print(f"{mbit} Mbit: full {copy_hours(mbit, incremental=False)}, incremental {copy_hours(mbit)}, "
              f"first fill {reseed_days(mbit)} nights")
