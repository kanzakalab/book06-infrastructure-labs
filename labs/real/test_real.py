"""Book 6's real-tool track: runs only with POLICYDESK_REAL=1 and Book 1's compose stack, so `make check` stays offline."""

from __future__ import annotations

import os
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))


@unittest.skipUnless(os.environ.get("POLICYDESK_REAL") == "1", "set POLICYDESK_REAL=1 with Ollama and qwen2.5:3b")
class TestRealTokens(unittest.TestCase):
    def test_bangla_takes_several_times_the_tokens_per_word(self) -> None:
        from real.run_tokens_per_word import main
        r = main()
        self.assertGreater(r["policy_tokens_per_word"]["bn"], 3 * r["policy_tokens_per_word"]["en"])


@unittest.skipUnless(os.environ.get("POLICYDESK_REAL") == "1", "set POLICYDESK_REAL=1 (reads labs/real/measured_kv_cache.json)")
class TestKvCache(unittest.TestCase):
    def test_chapter_0_formula_is_within_15_percent_of_the_server_and_prefill_grows_with_the_prompt(self) -> None:
        import json
        m = json.loads((Path(__file__).with_name("measured_kv_cache.json")).read_text(encoding="utf-8"))
        for name in ("qwen2.5:7b-instruct", "qwen2.5:3b"):
            r = m[name]
            self.assertLess(abs(r["measured MB per token"] / r["formula MB per token"] - 1), 0.15, name)
        speed = m["qwen2.5:7b-instruct"]["speed by prompt length"]
        self.assertGreater(speed[-1]["prefill s"], 20 * speed[0]["prefill s"])


@unittest.skipUnless(os.environ.get("POLICYDESK_REAL") == "1", "set POLICYDESK_REAL=1 (reads labs/real/measured_batching.json)")
class TestBatching(unittest.TestCase):
    def test_batching_raises_throughput_at_every_step_and_writes_the_same_answers(self) -> None:
        import json
        runs = json.loads((Path(__file__).with_name("measured_batching.json")).read_text(encoding="utf-8"))["runs"]
        rates = [r["tokens per second"] for r in runs]
        self.assertEqual(rates, sorted(rates))
        self.assertGreater(rates[-1], 3 * rates[0])
        self.assertEqual(len({r["tokens"] for r in runs}), 1)


if __name__ == "__main__":
    unittest.main()
