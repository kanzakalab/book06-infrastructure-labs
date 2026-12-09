"""Chapters 0 and 13 on real tools: what a context window costs in memory and in speed, on a real model server.

Chapter 0 computes the key-value cache per token from a model's shape (2 x layers x KV heads x head dimension x
bytes). Here the shape is read from the server, the formula is applied, and the server's own memory figure is read
as the model is loaded with longer and longer context windows. The slope of memory against context is the cache
per token the server actually allocates. Then the 7B model answers with prompts of growing length, to show what a
long context costs in prefill and decode speed.

    python3 labs/real/run_kv_cache.py        # needs a local Ollama; writes labs/real/measured_kv_cache.json
"""

from __future__ import annotations

import json
import os
import urllib.request
from pathlib import Path

URL = os.environ.get("OLLAMA_URL", "http://localhost:11434")
MODELS = os.environ.get("KV_MODELS", "qwen2.5:7b-instruct,qwen2.5:3b").split(",")
CONTEXTS = [2048, 8192, 16384, 32768]
PROMPT_WORDS = [300, 3000, 12000]
OUT = Path(__file__).with_name("measured_kv_cache.json")
FILLER = ("Refunds on monthly plans are allowed within 30 days of payment. VAT is computed per invoice line at "
          "15 percent. A paid invoice is never edited; corrections are made with a credit note. ")


def post(path: str, body: dict) -> dict:
    req = urllib.request.Request(f"{URL}{path}", data=json.dumps(body).encode(), headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=900) as resp:
        return json.loads(resp.read())


def loaded_bytes(model: str) -> int:
    with urllib.request.urlopen(f"{URL}/api/ps", timeout=30) as resp:
        return next(m["size_vram"] for m in json.loads(resp.read())["models"] if m["name"] == model)


def formula_mb_per_token(model: str) -> float:
    info = post("/api/show", {"model": model})["model_info"]
    arch = info["general.architecture"]
    layers, kv_heads = info[f"{arch}.block_count"], info[f"{arch}.attention.head_count_kv"]
    head_dim = info[f"{arch}.embedding_length"] // info[f"{arch}.attention.head_count"]
    return 2 * layers * kv_heads * head_dim * 2 / 1e6                 # keys and values, 16-bit


def memory_by_context(model: str) -> dict:
    sizes = {}
    for ctx in CONTEXTS:
        post("/api/generate", {"model": model, "keep_alive": 0})          # unload, so the next load uses the new size
        post("/api/generate", {"model": model, "prompt": "hi", "stream": False, "keep_alive": "5m",
                               "options": {"num_ctx": ctx, "num_predict": 1}})
        sizes[ctx] = loaded_bytes(model)
    slope = (sizes[CONTEXTS[-1]] - sizes[CONTEXTS[0]]) / (CONTEXTS[-1] - CONTEXTS[0]) / 1e6
    return {"loaded GB by context": {c: round(b / 1e9, 2) for c, b in sizes.items()},
            "measured MB per token": round(slope, 4), "formula MB per token": round(formula_mb_per_token(model), 4)}


def speed_by_prompt(model: str) -> list[dict]:
    rows = []
    for words in PROMPT_WORDS:
        text = " ".join(FILLER.split() * (words // len(FILLER.split()) + 1))[: words * 7]
        r = post("/api/generate", {"model": model, "stream": False, "keep_alive": "5m",
                                   "prompt": text + f"\n\nRequest {words}: in one sentence, how long is the refund window?",
                                   "options": {"num_ctx": 32768, "num_predict": 64, "temperature": 0}})
        rows.append({"prompt tokens": r["prompt_eval_count"],
                     "prefill s": round(r["prompt_eval_duration"] / 1e9, 2),
                     "prefill tokens/s": round(r["prompt_eval_count"] / (r["prompt_eval_duration"] / 1e9)),
                     "decode tokens/s": round(r["eval_count"] / (r["eval_duration"] / 1e9), 1)})
        print(model, rows[-1], flush=True)
    return rows


def main() -> dict:
    result = {}
    for model in MODELS:
        result[model] = memory_by_context(model)
        print(model, json.dumps(result[model]), flush=True)
    result[MODELS[0]]["speed by prompt length"] = speed_by_prompt(MODELS[0])
    OUT.write_text(json.dumps(result, indent=1) + "\n", encoding="utf-8")
    return result


if __name__ == "__main__":
    main()
