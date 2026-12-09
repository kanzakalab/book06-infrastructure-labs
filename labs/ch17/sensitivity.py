"""Total cost of ownership, continued: which inputs could change the decision, what a GPU's life and resale
do to its monthly cost, and the energy in each answer. Figures are placeholders, in thousands of taka
unless stated.

    python3 labs/ch17/sensitivity.py
"""

from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from ch00.sovereign import step_ms  # noqa: E402
from ch17 import tco as model  # noqa: E402

# --- 10. Which inputs matter -----------------------------------------------------------------------------------

INPUTS = {  # name: (where it lives, key)
    "hardware price": ("own, colocated", "upfront"),
    "colocation fee": ("own, colocated", "monthly"),
    "staff to run owned GPUs": ("own, colocated", "staff"),
    "bare-metal rent": ("bare metal, local", "monthly"),
    "staff to run rented GPUs": ("bare metal, local", "staff"),
    "engineer's cost": (None, "STAFF_MONTH"),
}


def margin(gpus: int = 4, busy: float = 230) -> int:
    """How much cheaper owning is than renting bare metal in the country, over the model's life."""
    return model.tco("bare metal, local", gpus, busy) - model.tco("own, colocated", gpus, busy)


def tornado(swing: float = 0.3, gpus: int = 4) -> list[tuple[str, int, int]]:
    """Move each input down and up by `swing` and record the margin; widest swing first."""
    rows = []
    for name, (option, key) in INPUTS.items():
        values = []
        for f in (1 - swing, 1 + swing):
            if option is None:
                saved = model.STAFF_MONTH
                model.STAFF_MONTH = saved * f
            else:
                saved = model.OPTIONS[option][key]
                model.OPTIONS[option][key] = saved * f
            try:
                values.append(margin(gpus))
            finally:
                if option is None:
                    model.STAFF_MONTH = saved
                else:
                    model.OPTIONS[option][key] = saved
        rows.append((name, min(values), max(values)))
    return sorted(rows, key=lambda r: r[1] - r[2])


# --- 11. Life and resale ---------------------------------------------------------------------------------------------

def per_gpu_month(life_months: int, resale_share: float, upfront: float = 1315, monthly: float = 32,
                  staff_per_gpu_month: float = 37.5) -> float:
    """Owned GPU cost per month of service: purchase less resale, spread over its life, plus running costs."""
    return round((upfront * (1 - resale_share)) / life_months + monthly + staff_per_gpu_month, 1)


# --- 12. Energy in an answer -----------------------------------------------------------------------------------------

def energy_per_answer(batch: int, answer_tokens: int = 300, idle_w: float = 90, full_w: float = 350, pue: float = 1.6,
                      taka_per_kwh: float = 12.0) -> dict:
    """GPU power rises with batch towards its maximum; tokens per second rise faster. Energy is measured at the
    facility's meter, so it includes cooling."""
    watts = idle_w + (full_w - idle_w) * min(1.0, batch / 50)
    tokens_s = batch * 1000 / step_ms(batch)
    wh = watts * pue * answer_tokens / tokens_s / 3600
    return {"batch": batch, "Wh per answer": round(wh, 2), "taka per 1,000 answers": round(wh * taka_per_kwh, 1)}


if __name__ == "__main__":
    print("owning is cheaper by", margin(), "thousand taka over 36 months")
    for name, lo, hi in tornado():
        print(f"  {name:26s} {lo:7d} .. {hi:7d}")
    for life, resale in ((24, 0.4), (36, 0.2), (48, 0.05)):
        print(f"life {life} months, resale {resale}: {per_gpu_month(life, resale)} per GPU-month")
    for b in (1, 8, 26, 50):
        print(energy_per_answer(b))
