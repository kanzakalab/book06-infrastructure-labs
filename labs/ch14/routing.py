"""Multi-GPU, continued: what the second option, routing only the hardest questions to the larger model, would
have needed. Shares and rates are placeholders.

    python3 labs/ch14/routing.py
"""

from __future__ import annotations


def routed(peak_per_s: float = 5, hard_share: float = 0.12, recall: float = 0.8, false_share: float = 0.05,
           large_answer_s: float = 24, large_slots: int = 19) -> dict:
    """A router sends questions it thinks are hard to the larger model. It finds `recall` of the truly hard ones
    and also sends a share of easy ones by mistake. Returns the larger model's concurrent load against its slots."""
    to_large = peak_per_s * (hard_share * recall + (1 - hard_share) * false_share)
    concurrent = to_large * large_answer_s
    return {"to large per s": round(to_large, 2), "concurrent on large": round(concurrent, 1),
            "fits two GPUs": concurrent <= large_slots, "hard questions missed per s": round(peak_per_s * hard_share * (1 - recall), 2)}


if __name__ == "__main__":
    print("router as estimated:", routed())
    print("a router that sends fewer easy questions:", routed(false_share=0.01))
