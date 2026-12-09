"""Sovereign and air-gapped, continued: a transfer bundle carries only what the cage does not already have.
Sizes and rates are placeholders.

    python3 labs/ch16/bundle.py
"""

from __future__ import annotations

RELEASE = {  # artifact layer or file: megabytes
    "gpu runtime base": 700, "python dependencies": 450, "application code": 40, "engine image": 1300,
    "model weights": 8000, "charts and manifests": 2, "sboms and signatures": 6,
}


def bundle_mb(release: dict = RELEASE, in_cage: set[str] = frozenset()) -> float:
    return sum(mb for name, mb in release.items() if name not in in_cage)


def carry_minutes(mb: float, write_mb_s: float = 180.0, verify_mb_s: float = 400.0, ceremony_min: float = 45.0) -> float:
    """Write the bundle to the transfer disk outside, carry it in with two signatures (the ceremony), then verify
    every checksum inside before import."""
    return round(ceremony_min + mb / write_mb_s / 60 + mb / verify_mb_s / 60, 1)


if __name__ == "__main__":
    full = bundle_mb()
    code_only = bundle_mb(in_cage={"gpu runtime base", "python dependencies", "engine image", "model weights"})
    print(f"full bundle {full} MB, {carry_minutes(full)} min | code release {code_only} MB, {carry_minutes(code_only)} min")
