"""What it takes to keep a customer's data in the country: every path that crosses the border, and the
arithmetic of hosting a model yourself (memory, throughput, GPUs, power, cooling, cost). Every hardware,
power, and price figure is a placeholder for teaching.

    python3 labs/ch00/sovereign.py
"""

from __future__ import annotations

import random

# --- 1. Where does a bank customer's question go today? --------------------------------------------

FLOWS = [  # (from, to, where the receiver runs, what crosses: "text" = customer text, "meta" = no text)
    ("branch staff", "chat widget", "in country", "text"),
    ("chat widget", "PolicyDesk services", "cloud region abroad", "text"),
    ("PolicyDesk services", "gateway", "cloud region abroad", "text"),
    ("gateway", "primary model provider", "abroad", "text"),
    ("gateway", "secondary model provider", "abroad", "text"),
    ("PolicyDesk services", "tracing service", "abroad", "text"),
    ("PolicyDesk services", "error reporting", "abroad", "text"),
    ("PolicyDesk services", "document and vector stores", "cloud region abroad", "text"),
    ("document and vector stores", "backups", "cloud region abroad", "text"),
    ("voice line", "speech vendor", "abroad", "text"),
    ("gateway", "metering", "cloud region abroad", "meta"),
    ("metering", "invoices", "cloud region abroad", "meta"),
    ("CI pipeline", "container registry", "abroad", "meta"),
]


def audit(flows=FLOWS) -> dict:
    """Flows the bank's condition rules out: any text that leaves the country, and any metadata that
    leaves it, since the bank wants machines it can inspect."""
    out = [f for f in flows if f[2] != "in country"]
    return {"flows": len(flows), "carry text abroad": sum(f[3] == "text" for f in out),
            "carry only metadata abroad": sum(f[3] == "meta" for f in out),
            "receivers to bring home": sorted({f[1] for f in out})}


# --- 2. Memory: weights and the KV cache ------------------------------------------------------------

MODELS = {  # placeholder open models: parameters, layers, key-value heads, head dimension
    "open-8b": {"params": 8e9, "layers": 32, "kv_heads": 8, "head_dim": 128},
    "open-70b": {"params": 70e9, "layers": 80, "kv_heads": 8, "head_dim": 128},
}


def weights_gb(model: str, bits: int) -> float:
    return round(MODELS[model]["params"] * bits / 8 / 1e9, 1)


def kv_mb_per_token(model: str, kv_bits: int = 16) -> float:
    m = MODELS[model]
    return round(2 * m["layers"] * m["kv_heads"] * m["head_dim"] * kv_bits / 8 / 1e6, 3)


def sequences(model: str, bits: int, gpu_gb: float, context: int = 4096, overhead_gb: float = 2.0) -> int:
    """How many full-length conversations fit in one GPU's memory beside the weights."""
    free = gpu_gb - weights_gb(model, bits) - overhead_gb
    return max(0, int(free * 1000 // (kv_mb_per_token(model) * context)))


# --- 3. Throughput against latency -------------------------------------------------------------------

def step_ms(batch: int, base: float = 20.0, per_seq: float = 0.6) -> float:
    """Time for one decode step that produces a token for every sequence in the batch (placeholder)."""
    return base + per_seq * batch


def batching(batches=(1, 8, 16, 32, 50, 64, 96, 128)) -> list[dict]:
    return [{"batch": b, "tokens per second": round(b * 1000 / step_ms(b)), "per user": round(1000 / step_ms(b), 1)}
            for b in batches]


def knee(min_per_user: float = 20.0) -> int:
    """Largest batch that still gives each user at least `min_per_user` tokens a second."""
    b = 1
    while 1000 / step_ms(b + 1) >= min_per_user:
        b += 1
    return b


# --- 4. How many GPUs for the bank ----------------------------------------------------------------------

def gpus_for(peak_per_second: float, answer_tokens: int, per_gpu_sequences: int, spare: int = 1) -> dict:
    """Concurrent answers by Little's law, then GPUs, then one more so that a failure is survivable."""
    per_user = 1000 / step_ms(per_gpu_sequences)
    seconds = answer_tokens / per_user
    concurrent = peak_per_second * seconds
    needed = -(-concurrent // per_gpu_sequences)
    return {"seconds per answer": round(seconds, 1), "concurrent answers": round(concurrent, 1),
            "gpus for load": int(needed), "gpus with a spare": int(needed) + spare}


# --- 5. Power, cooling, and the grid -----------------------------------------------------------------------

def power(gpus: int, gpu_w: int = 350, servers: int = 2, server_w: int = 500, other_w: int = 600, pue: float = 1.6) -> dict:
    it = gpus * gpu_w + servers * server_w + other_w
    return {"it kw": round(it / 1000, 2), "facility kw": round(it * pue / 1000, 2),
            "heat btu per hour": round(it / 1000 * 3412)}


def outages(weeks: int = 12, seed: int = 61) -> list[int]:
    """Minutes of each grid outage over some weeks: several short ones a week, occasionally a long one."""
    rng = random.Random(seed)
    out = []
    for _ in range(weeks):
        out += [rng.randint(2, 40) for _ in range(rng.randint(2, 5))]
        if rng.random() < 0.25:
            out.append(rng.randint(120, 360))
    return out


def downtime(events: list[int], ups_minutes: float, generator: bool, generator_start: float = 1.0, fuel_hours: float = 8.0) -> int:
    """Minutes the cluster is down: an outage longer than the batteries last, with no generator in time."""
    down = 0
    for m in events:
        if generator and generator_start < ups_minutes:
            down += max(0, m - fuel_hours * 60)
        else:
            down += max(0, m - ups_minutes)
    return int(down)


def minutes_to_throttle(start_c: float = 27.0, limit_c: float = 35.0, rise_per_min: float = 0.4) -> float:
    """With cooling off and servers on battery, the room warms until GPUs slow themselves down."""
    return round((limit_c - start_c) / rise_per_min, 1)


# --- 6. Owning against renting ------------------------------------------------------------------------------

def monthly_own(servers: int = 2, server_bdt: int = 2_500_000, months: int = 36, facility_kw: float = 4.8,
                tariff: float = 12.0, space: int = 60_000, staff: int = 150_000) -> int:
    capex = servers * server_bdt / months
    energy = facility_kw * 24 * 30 * tariff
    return round(capex + energy + space + staff)


def crossover(api_poisha_per_question: int = 25) -> int:
    """Questions a month at which owning costs the same as calling an API."""
    return round(monthly_own() * 100 / api_poisha_per_question)


if __name__ == "__main__":
    print("residency audit:", audit())
    for m, bits in (("open-8b", 16), ("open-8b", 8), ("open-70b", 4)):
        print(f"{m} at {bits}-bit: weights {weights_gb(m, bits)} GB, KV {kv_mb_per_token(m)} MB/token,"
              f" sequences on 24 GB {sequences(m, bits, 24)}, on 48 GB {sequences(m, bits, 48)}")
    for row in batching():
        print("  ", row)
    print("knee at 20 tokens/s per user: batch", knee())
    print("bank peak:", gpus_for(5, 300, sequences("open-8b", 8, 24)))
    p = power(4)
    print("power:", p)
    ev = outages()
    print(f"outages: {len(ev)} in 12 weeks, longest {max(ev)} min")
    print("down, 40 min of battery only:", downtime(ev, 40, False), "min; with a generator:", downtime(ev, 40, True), "min")
    print("cooling off: GPUs throttle after", minutes_to_throttle(), "min")
    print("owning per month (BDT):", monthly_own(), " crossover:", crossover(), "questions a month")
