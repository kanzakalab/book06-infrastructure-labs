"""Running an air-gapped cluster in a hot city: checking a transfer bundle at the gap, the room's
temperature during a cooling failure with and without shedding load, spares by lead time, and the landed
cost of a spare. Placeholder figures; electrical and cooling design needs qualified engineers.

    python3 labs/ch16/sovereign.py
"""

from __future__ import annotations

import hashlib
import hmac
import math

KEY = b"transfer signing key (placeholder; real transfers use an asymmetric key)"


def manifest(files: dict[str, bytes]) -> dict:
    listing = {name: hashlib.sha256(data).hexdigest() for name, data in sorted(files.items())}
    sig = hmac.new(KEY, repr(sorted(listing.items())).encode(), hashlib.sha256).hexdigest()
    return {"files": listing, "signature": sig}


def import_check(arrived: dict[str, bytes], m: dict, needs: dict[str, list[str]], already_inside: set[str]) -> list[str]:
    """Inside the gap: the manifest's signature, every file's checksum, nothing extra, and every
    dependency present in the bundle or already inside."""
    problems = []
    expected = hmac.new(KEY, repr(sorted(m["files"].items())).encode(), hashlib.sha256).hexdigest()
    if not hmac.compare_digest(expected, m["signature"]):
        problems.append("manifest signature invalid")
    for name, digest in m["files"].items():
        if name not in arrived:
            problems.append(f"missing {name}")
        elif hashlib.sha256(arrived[name]).hexdigest() != digest:
            problems.append(f"altered {name}")
    problems += [f"unlisted {n}" for n in arrived if n not in m["files"]]
    for name, deps in needs.items():
        problems += [f"{name} needs {d}" for d in deps if d not in arrived and d not in already_inside]
    return problems


LEVELS = {"full load": 3.0, "batch stopped": 2.2, "batch stopped, GPUs capped": 1.6}   # kW of heat


def room(minutes: int, kw: float, start: float = 26.0, limit: float = 35.0, rise_per_kw_min: float = 0.11,
         loss_per_min: float = 0.05) -> int | None:
    """Minute at which the room reaches the GPUs' throttling point with cooling off, or None. Heat in
    rises with load; some leaks away through walls."""
    t = start
    for m in range(1, minutes + 1):
        t += kw * rise_per_kw_min - loss_per_min
        if t >= limit:
            return m
    return None


def spares(units: int, yearly_failure_rate: float, lead_weeks: float, target: float = 0.99) -> int:
    """Smallest stock such that the chance of more failures than spares during one lead time stays below
    1 - target (Poisson)."""
    lam = units * yearly_failure_rate * lead_weeks / 52
    stock, cumulative, term = 0, math.exp(-lam), math.exp(-lam)
    while cumulative < target:
        stock += 1
        term *= lam / stock
        cumulative += term
    return stock


def landed(price: int, duty_rate: float, freight: int) -> int:
    """Price at the door: item, freight, and duty on both (placeholder rates)."""
    return round((price + freight) * (1 + duty_rate))


if __name__ == "__main__":
    files = {"model-server.img": b"image", "engine.img": b"engine", "weights.manifest": b"manifest"}
    m = manifest(files)
    needs = {"model-server.img": ["engine.img", "gpu-runtime-base.img"]}
    print("clean bundle:", import_check(files, m, needs, {"gpu-runtime-base.img"}) or "accepted")
    tampered = {**files, "engine.img": b"engine!", "notes.txt": b"x"}
    print("tampered bundle:", import_check(tampered, m, needs, {"gpu-runtime-base.img"}))
    print("forgotten base:", import_check(files, m, needs, set()))
    for name, kw in LEVELS.items():
        print(f"cooling off, {name}: throttle at minute", room(120, kw))
    for weeks in (1, 6, 12):
        print(f"spare power supplies for 8 units, lead {weeks} weeks:", spares(8, 0.08, weeks),
              "| spare GPUs for 4:", spares(4, 0.05, weeks))
    print("landed cost of a GPU (placeholder):", landed(900_000, 0.37, 60_000))
