"""Object storage, continued: keeping many tuned versions of a model costs whole copies of its weights, or only
the small adapters that change them. Sizes are placeholders.

    python3 labs/ch11/adapters.py
"""

from __future__ import annotations


def store_gb(versions: int, base_gb: float = 8.0, adapter_gb: float = 0.16, adapters: bool = False) -> float:
    """Full copies store every version's weights; adapters store the base once and a small file per version."""
    return round(base_gb + (versions - 1) * (adapter_gb if adapters else base_gb), 2)


def switch_seconds(adapters: bool, read_gb_s: float = 0.5, adapter_gb: float = 0.16, base_gb: float = 8.0) -> float:
    """Seconds to change a serving GPU from one version to another: reload all weights, or load one adapter."""
    return round((adapter_gb if adapters else base_gb) / read_gb_s, 1)


if __name__ == "__main__":
    for n in (1, 10, 40):
        print(f"{n} versions: full copies {store_gb(n)} GB, adapters {store_gb(n, adapters=True)} GB")
    print("switch versions:", switch_seconds(False), "s full,", switch_seconds(True), "s adapter")
