"""GPU platforms, continued: an image's GPU libraries need a minimum driver, and a node pool's driver is checked
against every image before a rollout. Versions are placeholders.

    python3 labs/ch15/compat.py
"""

from __future__ import annotations

POOLS = {"gpu-a": 550, "gpu-b": 535}                      # driver version per node pool
IMAGES = {"model-server:6.3": 535, "engine:2.1": 550, "embedder:1.4": 525, "judge:1.0": 550}   # minimum driver


def compatible(pools: dict = POOLS, images: dict = IMAGES, placement: dict | None = None) -> list[str]:
    """Problems: an image placed on a pool whose driver is older than the image needs."""
    placement = placement or {img: list(pools) for img in images}
    return [f"{img} needs driver {need}, {pool} has {pools[pool]}"
            for img, need in images.items() for pool in placement[img] if pools[pool] < need]


if __name__ == "__main__":
    print(compatible())
    print("after pinning engine and judge to gpu-a:",
          compatible(placement={"model-server:6.3": ["gpu-a", "gpu-b"], "engine:2.1": ["gpu-a"],
                                "embedder:1.4": ["gpu-a", "gpu-b"], "judge:1.0": ["gpu-a"]}))
