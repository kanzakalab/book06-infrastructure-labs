"""Serving one model on several GPUs: tensor parallelism over fast and slow links, pipeline bubbles,
mixture-of-experts memory and compute, and hot experts. Placeholder figures for teaching.

    python3 labs/ch14/parallel.py
"""

from __future__ import annotations

LINKS = {"nvlink": 300.0, "pcie": 25.0, "network": 1.25}   # GB/s between GPUs, placeholders


def tensor_parallel(gpus: int, link: str, compute_ms: float = 60.0, layers: int = 80, sync_mb: float = 1.6) -> dict:
    """Each step's matrix work is split across GPUs, but every layer ends with an exchange of results
    (an all-reduce) whose time depends on the link."""
    comm = 0.0 if gpus == 1 else layers * 2 * (gpus - 1) / gpus * sync_mb / LINKS[link]
    step = compute_ms / gpus + comm
    speedup = compute_ms / step
    return {"gpus": gpus, "link": link, "step ms": round(step, 1), "speed-up": round(speedup, 2),
            "efficiency": round(speedup / gpus, 2)}


def fits(params_b: float, bits: int, gpus: int, gpu_gb: float = 24.0, reserve_gb: float = 4.0) -> dict:
    """Weights split evenly across GPUs; each keeps some memory for the cache and runtime."""
    per_gpu = params_b * bits / 8 / gpus
    return {"weights per gpu gb": round(per_gpu, 1), "fits": per_gpu <= gpu_gb - reserve_gb}


def bubble(stages: int, microbatches: int) -> float:
    """Pipeline parallelism idles each stage while the pipeline fills and drains."""
    return round((stages - 1) / (microbatches + stages - 1), 2)


def moe(total_b: float, active_b: float, bits: int = 8) -> dict:
    """A mixture of experts holds every expert in memory but runs only a few per token."""
    return {"memory gb": round(total_b * bits / 8, 1), "compute like a dense model of": active_b}


def hot_experts(loads: list[int]) -> dict:
    """With experts spread over GPUs, the busiest GPU sets each step's time."""
    mean = sum(loads) / len(loads)
    return {"busiest / mean": round(max(loads) / mean, 2), "time lost": round(1 - mean / max(loads), 2)}


if __name__ == "__main__":
    for link in ("nvlink", "pcie"):
        for g in (1, 2, 4):
            print(tensor_parallel(g, link))
    print("4 GPUs across two servers:", tensor_parallel(4, "network"))
    for g in (1, 2, 4):
        print(f"70B at 4-bit on {g} x 24 GB:", fits(70, 4, g))
    print("pipeline bubble, 4 stages, 4 vs 16 microbatches:", bubble(4, 4), bubble(4, 16))
    print("mixture of experts 47B total, 13B active:", moe(47, 13))
    print("expert load even:", hot_experts([25, 25, 25, 25]), "| skewed:", hot_experts([46, 18, 18, 18]))
