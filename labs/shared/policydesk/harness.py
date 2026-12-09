"""The smallest useful harness: validate every output, retry a malformed one, refuse rather than guess."""

from __future__ import annotations

import json
import random
import re

from shared.policydesk.golden import POLICIES

REFUSAL = {"answer": "I can't answer that reliably. A person from support will follow up.", "policy_id": None}
POLICY_ID = re.compile(r"^POL-[A-Z]+-\d{2}$")


def parse(raw: str) -> dict | None:
    """The agreed shape, or None: a JSON object with a string answer and a policy id that exists."""
    try:
        out = json.loads(raw)
    except ValueError:
        return None
    if not isinstance(out, dict) or not isinstance(out.get("answer"), str):
        return None
    if not isinstance(out.get("policy_id"), str) or not POLICY_ID.match(out["policy_id"]) or out["policy_id"] not in POLICIES:
        return None
    return out


def ask(model, case: dict, rng: random.Random, retries: int = 2) -> tuple[dict, int]:
    """(answer, calls made). Retries a malformed output; after the last retry, refuses."""
    for attempt in range(retries + 1):
        out = parse(model.complete(case, rng))
        if out is not None:
            return out, attempt + 1
    return REFUSAL, retries + 1


def ask_raw(model, case: dict, rng: random.Random) -> tuple[dict | None, int]:
    """No harness: one call, whatever comes back."""
    return parse(model.complete(case, rng)), 1


BN_DIGITS = str.maketrans("০১২৩৪৫৬৭৮৯", "0123456789")
# The same fact as a Bangla answer writes it (Chapter 6's lesson: compare digits after normalising them).
FACT_FORMS = {"30 days": ["30 দিন"], "45 days": ["45 দিন"], "15 percent": ["15%", "15 শতাংশ"],
              "credit note": ["ক্রেডিট নোট"], "2 working days": ["2 কার্যদিবস", "2 কর্মদিবস"],
              "6 years": ["6 বছর"], "exempt": ["অব্যাহতি"], "per invoice line": ["প্রতি লাইন", "প্রতিটি লাইন"]}


def correct(case: dict, out: dict | None) -> bool:
    """The right policy, and its fact in English or as a Bangla answer writes it."""
    if out is None or out.get("policy_id") != case["policy_id"]:
        return False
    text = out["answer"].translate(BN_DIGITS)
    return case["fact"] in text or any(form in text for form in FACT_FORMS.get(case["fact"], []))


def correct_english_only(case: dict, out: dict | None) -> bool:
    """The check before a real model answered in Bangla: kept to measure what it missed (Appendix I)."""
    return out is not None and out.get("policy_id") == case["policy_id"] and case["fact"] in out["answer"]
