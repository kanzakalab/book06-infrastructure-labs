"""Multi-GPU, continued: a model split across GPUs fails when any of them fails, how many answers the larger
model can judge in a night, and how far its verdicts agree with people's. Rates and counts are placeholders.

    python3 labs/ch14/judge.py
"""

from __future__ import annotations

# --- 8. A group is as available as all its members ------------------------------------------------------------------

def group_up(gpus: int, gpu_up: float = 0.995) -> float:
    """A tensor-parallel group runs only while every GPU in it runs."""
    return round(gpu_up ** gpus, 4)


def night_lost_minutes(gpus: int, failures_per_gpu_year: float = 2.0, night_h: float = 7.0,
                       checkpoint_min: float = 10.0) -> float:
    """Expected judging minutes lost per night: a failure of any GPU in the group restarts the whole job from its
    last checkpoint, losing on average half a checkpoint interval."""
    per_night = gpus * failures_per_gpu_year * night_h / (365 * 24)
    return round(per_night * checkpoint_min / 2, 3)


# --- 9. A night's judging --------------------------------------------------------------------------------------------

def max_batch(kv_free_gb: float = 12.0, kv_mb_per_token: float = 0.328, seq_tokens: int = 1950) -> int:
    """Sequences whose cache fits beside the weights on the two GPUs: question, answer, and verdict together."""
    return int(kv_free_gb * 1024 / (kv_mb_per_token * seq_tokens))


def judged_per_night(batch: int, step_ms_at_1: float = 22.7, step_growth: float = 0.012, tokens_per_verdict: int = 450,
                     night_h: float = 7.0) -> dict:
    """The large model on two GPUs at night: no user waits, so the batch is set for throughput. Each step serves
    `batch` sequences and lengthens as the batch grows."""
    step = step_ms_at_1 * (1 + step_growth * (batch - 1))
    tokens_s = batch * 1000 / step
    return {"batch": batch, "fits": batch <= max_batch(), "tokens/s": round(tokens_s),
            "verdicts": int(tokens_s * night_h * 3600 / tokens_per_verdict)}


# --- 10. Does the judge agree with people? ----------------------------------------------------------------------------

def agreement(both_bad: int, judge_only: int, people_only: int, both_good: int) -> dict:
    """From reviewers' labels on answers the judge also scored: raw agreement, Cohen's kappa (agreement beyond chance),
    the share of the judge's flags people confirm, and the share of people's flags the judge finds."""
    n = both_bad + judge_only + people_only + both_good
    observed = (both_bad + both_good) / n
    judge_bad, people_bad = (both_bad + judge_only) / n, (both_bad + people_only) / n
    chance = judge_bad * people_bad + (1 - judge_bad) * (1 - people_bad)
    return {"agreement": round(observed, 2), "kappa": round((observed - chance) / (1 - chance), 2),
            "flags confirmed": round(both_bad / (both_bad + judge_only), 2) if both_bad + judge_only else None,
            "bad answers found": round(both_bad / (both_bad + people_only), 2)}


if __name__ == "__main__":
    print("available:", {n: group_up(n) for n in (1, 2, 4)})
    print("judging minutes lost per night:", {n: night_lost_minutes(n) for n in (2, 4)})
    print("largest batch that fits:", max_batch())
    for b in (1, 8, max_batch(), 64):
        print(judged_per_night(b))
    print("first 200 labels:", agreement(18, 22, 6, 154))
    print("after the rubric:", agreement(21, 7, 4, 168))
    print("always says fine:", agreement(0, 0, 24, 176))
