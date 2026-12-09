"""Chapter 13 on real tools: tokens per word for the same content in English, Bangla, and Banglish.

    python3 labs/real/run_tokens_per_word.py    # needs Ollama; writes labs/real/measured_tokens_per_word.json
"""

from __future__ import annotations

import importlib.util
import json
import os
import urllib.request
from pathlib import Path

LABS = Path(__file__).resolve().parents[1]
URL = os.environ.get("OLLAMA_URL", "http://localhost:11434")
MODEL = os.environ.get("TOKENIZER_MODEL", "qwen2.5:3b")
OUT = Path(__file__).with_name("measured_tokens_per_word.json")


def tokens(text: str) -> int:
    body = {"model": MODEL, "prompt": text, "raw": True, "stream": False, "options": {"num_predict": 1}}
    req = urllib.request.Request(f"{URL}/api/generate", data=json.dumps(body).encode(),
                                 headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=300) as resp:
        return json.loads(resp.read())["prompt_eval_count"]


def book4_topics() -> list:
    spec = importlib.util.spec_from_file_location("golden4", LABS / "shared" / "policydesk" / "golden.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module.TOPICS


def main() -> dict:
    topics = book4_topics()
    texts = {lang: " ".join(t[i] for t in topics) for i, lang in enumerate(("en", "bn", "banglish"))}
    corpus = LABS / "shared" / "corpus"
    texts_policy = {"en": (corpus / "refund-policy.md").read_text(encoding="utf-8"),
                    "bn": (corpus / "refund-policy.bn.md").read_text(encoding="utf-8")}
    per_word = {lang: round(tokens(t) / len(t.split()), 2) for lang, t in texts.items()}
    per_word_policy = {lang: round(tokens(t) / len(t.split()), 2) for lang, t in texts_policy.items()}
    result = {"tokenizer": MODEL, "questions_tokens_per_word": per_word, "policy_tokens_per_word": per_word_policy}
    OUT.write_text(json.dumps(result, indent=1) + "\n", encoding="utf-8")
    print(json.dumps(result, indent=1))
    return result


if __name__ == "__main__":
    main()
