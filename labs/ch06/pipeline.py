"""One pipeline for three kinds of artifact (code, prompts, models): the stages each needs, the
evaluation gate, provenance that ties a release to what produced it, and a rollback for each kind.
Durations are placeholders.

    python3 labs/ch06/pipeline.py
"""

from __future__ import annotations

import hashlib
import json

STAGES = {  # stage: minutes
    "unit tests": 6, "build and sign image": 9, "deployment checks": 1, "golden set, per tenant and language": 14,
    "leakage suite": 8, "safety and refusal suite": 12, "load test at the knee": 25, "weights checksum": 3,
    "transfer into the cage": 45,
}
ROUTES = {
    "code": ["unit tests", "build and sign image", "deployment checks", "golden set, per tenant and language",
             "leakage suite", "transfer into the cage"],
    "prompt": ["golden set, per tenant and language", "leakage suite", "transfer into the cage"],
    "model": ["weights checksum", "golden set, per tenant and language", "safety and refusal suite",
              "leakage suite", "load test at the knee", "transfer into the cage"],
}


def duration(kind: str) -> int:
    return sum(STAGES[s] for s in ROUTES[kind])


def gate(baseline: dict[str, float], candidate: dict[str, float], max_drop: float = 0.02) -> list[str]:
    """Slices whose score fell by more than the allowed drop. (Book 4's gate uses paired intervals; the
    lab keeps only the decision.)"""
    return sorted(s for s in baseline if candidate.get(s, 0.0) < baseline[s] - max_drop)


BASE = {"nilgiri bn": 0.91, "nilgiri en": 0.93, "nilgiri banglish": 0.88}
PROMPT_2_4 = {"nilgiri bn": 0.92, "nilgiri en": 0.94, "nilgiri banglish": 0.89}
PROMPT_2_5 = {"nilgiri bn": 0.85, "nilgiri en": 0.94, "nilgiri banglish": 0.88}


def record(kind: str, inputs: dict, gate_failures: list[str]) -> dict:
    """A release record: what produced it, and the gate result, hashed so it cannot be edited unnoticed."""
    body = {"kind": kind, "inputs": inputs, "gate": gate_failures or "passed"}
    return {**body, "hash": hashlib.sha256(json.dumps(body, sort_keys=True).encode()).hexdigest()[:12]}


def deployable(rec: dict) -> str:
    body = {k: v for k, v in rec.items() if k != "hash"}
    if hashlib.sha256(json.dumps(body, sort_keys=True).encode()).hexdigest()[:12] != rec["hash"]:
        return "refused: record altered"
    if rec["gate"] != "passed":
        return "refused: gate failed on " + ", ".join(rec["gate"])
    if rec["kind"] == "model" and "weights_sha256" not in rec["inputs"]:
        return "refused: no weights checksum"
    return "deployable"


def rollback_seconds(kind: str, previous_kept: bool = True) -> int:
    """From the decision to the old version serving. A prompt is a pointer read on each request; code is a
    GitOps revert and a rollout; a model is a pointer if the old one is still loaded, a reload if not."""
    if kind == "prompt":
        return 60 + 30                                  # approve the revert of the pointer, caches expire
    if kind == "code":
        return 25 * 60
    return 90 if previous_kept else 60 + 176 + 20 * 60  # switch traffic, or start, load, and roll out


if __name__ == "__main__":
    for k in ROUTES:
        print(f"{k}: {duration(k)} min through {len(ROUTES[k])} stages")
    print("gate 2.4:", gate(BASE, PROMPT_2_4) or "passed", "| gate 2.5:", gate(BASE, PROMPT_2_5))
    good = record("prompt", {"prompt": "nilgiri-2.4", "commit": "a1b2"}, gate(BASE, PROMPT_2_4))
    bad = record("prompt", {"prompt": "nilgiri-2.5", "commit": "c3d4"}, gate(BASE, PROMPT_2_5))
    edited = {**bad, "gate": "passed"}
    print("deployable:", deployable(good), "|", deployable(bad), "|", deployable(edited))
    print("model without checksum:", deployable(record("model", {"model": "open-8b@v2"}, [])))
    print("rollback seconds:", {k: rollback_seconds(k) for k in ROUTES}, "model, old unloaded:", rollback_seconds("model", False))
