"""PostgreSQL, continued: rewriting every embedding leaves dead rows behind, and the table grows until vacuum
reclaims them. Sizes and rates are placeholders.

    python3 labs/ch09/bloat.py
"""

from __future__ import annotations


def table_gb(rows_m: float = 1.2, row_kb: float = 3.2, rewrites: int = 3, vacuum_keeps_up: float = 0.0) -> dict:
    """Each re-embedding rewrites every row; an update writes a new row version and leaves the old one dead.
    Vacuum reclaims a share of dead rows between rewrites (0: none, 1: all). Returns the table's size."""
    live = rows_m * 1e6 * row_kb / 1024 ** 2
    dead = 0.0
    for _ in range(rewrites):
        dead += live
        dead *= 1 - vacuum_keeps_up
    return {"live gb": round(live, 2), "dead gb": round(dead, 2), "table gb": round(live + dead, 2)}


def swap_instead(rows_m: float = 1.2, row_kb: float = 3.2) -> dict:
    """Writing the new embeddings into a new table and swapping it in (Section on re-embedding) leaves no dead rows;
    the old table is dropped, which returns its space at once."""
    live = rows_m * 1e6 * row_kb / 1024 ** 2
    return {"peak gb": round(2 * live, 2), "after gb": round(live, 2)}


if __name__ == "__main__":
    print("no vacuum:", table_gb(), "| default vacuum:", table_gb(vacuum_keeps_up=0.5), "| tuned:", table_gb(vacuum_keeps_up=0.95))
    print("new table and swap:", swap_instead())
