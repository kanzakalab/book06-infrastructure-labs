"""PostgreSQL, continued: a connection pool sized by Little's law from the query rate and how long each query
holds a connection. Rates are placeholders.

    python3 labs/ch09/pool.py
"""

from __future__ import annotations


def pool_size(queries_s: float, hold_ms: float, headroom: float = 1.5) -> int:
    """Connections busy on average are rate times hold time; the pool adds headroom for bursts."""
    return int(-(-queries_s * hold_ms / 1000 * headroom // 1))


def held_by_answers(answers_s: float = 5, answer_s: float = 11, hold_whole_answer: bool = True) -> float:
    """If the answering service holds a connection for the whole streamed answer, the pool must hold every
    conversation in progress; if it holds one only per query, a handful."""
    return answers_s * answer_s if hold_whole_answer else round(answers_s * 3 * 0.008, 2)


if __name__ == "__main__":
    print("pool for 400 queries/s of 8 ms:", pool_size(400, 8))
    print("connections busy: held for the whole answer", held_by_answers(), "| per query", held_by_answers(hold_whole_answer=False))
