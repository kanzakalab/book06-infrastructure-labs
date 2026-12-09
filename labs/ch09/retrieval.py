"""PostgreSQL, continued: fusing keyword and vector rankings so that circular numbers are found as well as
paraphrases, and how long a replica that stops reading leaves the primary before its disk fills.
Rankings, rates, and sizes are placeholders.

    python3 labs/ch09/retrieval.py
"""

from __future__ import annotations

import random

# --- 10. Keyword and vector, fused -----------------------------------------------------------------------------

def rankings(queries: int = 400, identifier_share: float = 0.3, seed: int = 93) -> list[tuple[str, int | None, int | None]]:
    """For each query, the rank of the right passage in the keyword list and in the vector list (None: not in the
    top 50). Questions quoting a circular number are found by keyword; paraphrases by vectors."""
    rng = random.Random(seed)
    out = []
    for _ in range(queries):
        if rng.random() < identifier_share:
            out.append(("identifier", 1 + int(rng.random() < 0.1), rng.choice([None, None, rng.randint(4, 40)])))
        else:
            out.append(("paraphrase", rng.choice([None, None, rng.randint(2, 30)]), rng.randint(1, 4) if rng.random() < 0.9 else rng.randint(5, 30)))
    return out


def rrf(ranks: list[int | None], k: int = 60) -> float:
    """Reciprocal rank fusion: each list contributes 1/(k + rank)."""
    return sum(1 / (k + r) for r in ranks if r is not None)


def ranked_list(right_rank: int | None, rng: random.Random, pool: int = 2000, length: int = 50) -> list[int]:
    """A list of passage ids; passage 0 is the right one, at `right_rank` (1-based), the rest drawn from the pool."""
    others = rng.sample(range(1, pool), length)
    if right_rank is not None:
        others[right_rank - 1] = 0
    return others


def fused_rank(lists: list[list[int]]) -> int | None:
    score: dict[int, float] = {}
    for lst in lists:
        for r, doc in enumerate(lst, 1):
            score[doc] = score.get(doc, 0) + rrf([r])
    order = sorted(score, key=lambda d: -score[d])
    return order.index(0) + 1 if 0 in score else None


def hit_at(rows, n: int = 5, seed: int = 94) -> dict[str, float]:
    """Share of queries whose right passage is in the top n by keyword, by vector, and fused."""
    rng = random.Random(seed)
    kw = sum(r[1] is not None and r[1] <= n for r in rows)
    vec = sum(r[2] is not None and r[2] <= n for r in rows)
    fused = 0
    for _, a, b in rows:
        f = fused_rank([ranked_list(a, rng), ranked_list(b, rng)])
        fused += f is not None and f <= n
    q = len(rows)
    return {"keyword": round(kw / q, 2), "vector": round(vec / q, 2), "fused": round(fused / q, 2)}


def routed(rows, n: int = 5) -> float:
    """Fuse only when the question quotes an identifier (found by a pattern such as a circular number);
    otherwise use the vector list alone."""
    ident = [r for r in rows if r[0] == "identifier"]
    para = [r for r in rows if r[0] != "identifier"]
    return round((hit_at(ident, n)["fused"] * len(ident) + hit_at(para, n)["vector"] * len(para)) / len(rows), 2)


# --- 11. A replica that stops reading -------------------------------------------------------------------------

def hours_to_full(free_gb: float, wal_gb_per_h: float, cap_gb: float | None = None) -> dict:
    """A replication slot keeps every WAL segment the replica has not read. Without a cap the primary's disk fills;
    with a cap the slot is dropped at the cap and the replica must be rebuilt, but the primary keeps running."""
    if cap_gb is None or cap_gb >= free_gb:
        return {"primary disk full after h": round(free_gb / wal_gb_per_h, 1), "replica rebuild needed after h": None}
    return {"primary disk full after h": None, "replica rebuild needed after h": round(cap_gb / wal_gb_per_h, 1)}


if __name__ == "__main__":
    rows = rankings()
    print("top 5:", hit_at(rows))
    ident = [r for r in rows if r[0] == "identifier"]
    print("questions quoting a circular number:", hit_at(ident))
    print("paraphrases:", hit_at([r for r in rows if r[0] == "paraphrase"]))
    print("routed: fuse only for identifiers:", routed(rows))
    print("normal day:", hours_to_full(300, 4), "re-embedding:", hours_to_full(300, 22))
    print("re-embedding, slot capped at 120 GB:", hours_to_full(300, 22, 120))
