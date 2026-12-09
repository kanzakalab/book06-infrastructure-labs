"""CI/CD, continued: what flaky tests do to a pipeline, and how many golden-set questions a gate needs before
a two-point drop is a finding rather than noise. Rates and sizes are placeholders.

    python3 labs/ch06/evidence.py
"""

from __future__ import annotations

import random
from statistics import NormalDist

# --- 7. Flaky tests ----------------------------------------------------------------------------------------------

def pass_rate(tests: int, flake: float, retries: int = 0) -> float:
    """Chance a correct change passes, when each test fails spuriously with probability `flake` per attempt."""
    per_test = 1 - flake ** (retries + 1)
    return round(per_test ** tests, 3)


def expected_minutes(tests: int, flake: float, minutes: float, retries: int = 0) -> float:
    """Expected pipeline minutes until a correct change is green, rerunning the whole pipeline on a red."""
    return round(minutes / pass_rate(tests, flake, retries), 1)


# --- 8. How big a golden set ------------------------------------------------------------------------------------

def questions_needed(p: float = 0.91, drop: float = 0.02, alpha: float = 0.05, power: float = 0.8) -> int:
    """Questions per language for an independent-samples test to see a `drop` with the given error rates."""
    z = NormalDist()
    za, zb = z.inv_cdf(1 - alpha), z.inv_cdf(power)
    q = p - drop
    n = ((za * (2 * p * (1 - p)) ** 0.5 + zb * (p * (1 - p) + q * (1 - q)) ** 0.5) / drop) ** 2
    return int(n) + 1


def false_failures(n: int, p: float = 0.91, max_drop: float = 0.02, paired: bool = False, trials: int = 2000,
                   seed: int = 6, churn: float = 0.03) -> float:
    """How often the gate fails a candidate that is exactly as good as the baseline.

    Unpaired: baseline and candidate are scored on independent samples. Paired: both answer the same questions,
    and the candidate differs from the baseline on a share `churn` of them, as often right as wrong."""
    rng = random.Random(seed)
    fails = 0
    for _ in range(trials):
        if paired:
            changed = sum(rng.random() < churn for _ in range(n))
            worse = sum(rng.random() < 0.5 for _ in range(changed))
            diff = (changed - 2 * worse) / n
        else:
            a = sum(rng.random() < p for _ in range(n)) / n
            b = sum(rng.random() < p for _ in range(n)) / n
            diff = b - a
        fails += diff < -max_drop
    return round(fails / trials, 3)


if __name__ == "__main__":
    for r in (0, 1):
        print(f"400 tests, 0.2% flaky, {r} retry: pass {pass_rate(400, 0.002, r)}, expected {expected_minutes(400, 0.002, 18, r)} min")
    print("questions per language to see a 2-point drop:", questions_needed())
    for n in (200, 800):
        print(n, "questions: false failures unpaired", false_failures(n), "paired", false_failures(n, paired=True))
