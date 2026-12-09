from __future__ import annotations

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from ch13.engine import batching, jobs, knee, kv_slots, outputs, prefix_saving, speculative  # noqa: E402
from ch13.serving import load_test, run_out, token_gaps  # noqa: E402
from ch13.priority import waits  # noqa: E402
from ch13.tokens import capacity_share, per_answer  # noqa: E402

L = jobs()


class TestEngine(unittest.TestCase):
    def test_continuous_batching_triples_throughput(self) -> None:
        s, c = batching("static", L), batching("continuous", L)
        self.assertEqual((s["tokens per second"], c["tokens per second"]), (294, 945))
        self.assertLess(c["mean finish s"], s["mean finish s"] / 3)

    def test_paging_more_than_doubles_the_sequences_that_fit(self) -> None:
        self.assertEqual((kv_slots(14, 0.131, L, False), kv_slots(14, 0.131, L, True)), (26, 61))

    def test_prefix_caching_avoids_most_prefill(self) -> None:
        self.assertEqual(prefix_saving(), 0.73)

    def test_speculation_helps_only_as_far_as_drafts_are_accepted(self) -> None:
        self.assertEqual((speculative(0.6, 4), speculative(0.8, 4), speculative(0.8, 8)), (1.65, 2.4, 2.4))

    def test_a_grammar_makes_every_tool_call_parse(self) -> None:
        self.assertEqual((outputs(), outputs(constrained=True)), (0.966, 1.0))

    def test_the_knee_is_48(self) -> None:
        self.assertEqual(max(r["concurrency"] for r in knee() if r["ok"]), 48)


class TestServing(unittest.TestCase):
    def test_chunked_prefill_trades_the_newcomer_for_everyone_else(self) -> None:
        self.assertEqual(token_gaps(), {"longest gap ms": 990.0, "newcomer first token ms": 990.0})
        self.assertEqual(token_gaps(chunk=512), {"longest gap ms": 91.4, "newcomer first token ms": 1440.0})

    def test_admitting_on_the_prompt_triples_admission_at_a_recomputation_cost(self) -> None:
        self.assertEqual(run_out(policy="reserve"), {"admitted at once": 16, "recomputed tokens": 0})
        self.assertEqual(run_out(), {"admitted at once": 48, "recomputed tokens": 5131})

    def test_a_closed_loop_test_hides_the_stall_an_open_loop_test_shows(self) -> None:
        closed, opened = load_test("closed"), load_test("open")
        self.assertEqual((closed["p99 s"], closed["slow (over 2 s)"]), (0.25, 4))
        self.assertEqual((opened["p99 s"], opened["slow (over 2 s)"]), (16.9, 122))


class TestPriority(unittest.TestCase):
    def test_branch_questions_wait_behind_a_backlog_unless_they_go_first(self) -> None:
        self.assertEqual((waits(False)["median wait s"], waits(True)["median wait s"]), (149, 5))
        self.assertEqual(waits(True)["batch left"], 224)


class TestTokens(unittest.TestCase):
    def test_bangla_answers_take_more_tokens_and_cut_capacity_below_half(self) -> None:
        self.assertEqual(per_answer(), {"en": 181, "bn": 594, "banglish": 191})
        self.assertEqual(capacity_share(), 0.42)


if __name__ == "__main__":
    unittest.main()
