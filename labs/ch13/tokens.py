"""Inference engines, continued: the same answer takes more tokens in Bangla than in English with a tokenizer
trained mostly on English, and tokens are what the GPU and the cache pay for. The rates are measured with a real
tokenizer (qwen2.5's, labs/real/): an English answer takes 1.51 tokens a word, and the same content takes 3.28 times
as many tokens in Bangla and 1.05 times in Banglish. Another model's tokenizer gives other rates; measure yours.

    python3 labs/ch13/tokens.py
"""

from __future__ import annotations

EN_PER_WORD, CONTENT_RATIO = 1.51, {"en": 1.0, "bn": 3.28, "banglish": 1.05}
TOKENS_PER_WORD = {lang: round(EN_PER_WORD * r, 2) for lang, r in CONTENT_RATIO.items()}   # per English word of content
MIX = {"en": 0.3, "bn": 0.6, "banglish": 0.1}


def per_answer(words: int = 120) -> dict[str, float]:
    return {lang: round(words * r) for lang, r in TOKENS_PER_WORD.items()}


def capacity_share(mix: dict = MIX) -> float:
    """Answers per GPU-second relative to an all-English load: decode time scales with tokens per answer."""
    avg = sum(share * TOKENS_PER_WORD[lang] for lang, share in mix.items())
    return round(TOKENS_PER_WORD["en"] / avg, 2)


if __name__ == "__main__":
    print("tokens per 120-word answer:", per_answer())
    print("capacity for Nilgiri's mix, relative to English only:", capacity_share())
