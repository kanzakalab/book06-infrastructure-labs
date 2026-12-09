from __future__ import annotations

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from ch06.pipeline import BASE, PROMPT_2_4, PROMPT_2_5, deployable, duration, gate, record, rollback_seconds  # noqa: E402
from ch06.evidence import expected_minutes, false_failures, pass_rate, questions_needed  # noqa: E402
from ch06.batching import release  # noqa: E402


class TestPipeline(unittest.TestCase):
    def test_each_kind_has_its_own_route(self) -> None:
        self.assertEqual({k: duration(k) for k in ("code", "prompt", "model")}, {"code": 83, "prompt": 67, "model": 107})

    def test_the_gate_stops_the_bangla_drop(self) -> None:
        self.assertEqual((gate(BASE, PROMPT_2_4), gate(BASE, PROMPT_2_5)), ([], ["nilgiri bn"]))


class TestProvenance(unittest.TestCase):
    def test_only_a_passed_unaltered_record_deploys(self) -> None:
        good = record("prompt", {"prompt": "2.4"}, [])
        bad = record("prompt", {"prompt": "2.5"}, ["nilgiri bn"])
        self.assertEqual(deployable(good), "deployable")
        self.assertEqual(deployable(bad), "refused: gate failed on nilgiri bn")
        self.assertEqual(deployable({**bad, "gate": "passed"}), "refused: record altered")

    def test_a_model_needs_its_checksum(self) -> None:
        self.assertEqual(deployable(record("model", {"model": "v2"}, [])), "refused: no weights checksum")


class TestRollback(unittest.TestCase):
    def test_a_prompt_rolls_back_in_under_two_minutes(self) -> None:
        self.assertLess(rollback_seconds("prompt"), 120)

    def test_keeping_the_old_model_loaded_makes_its_rollback_fast(self) -> None:
        self.assertEqual((rollback_seconds("model"), rollback_seconds("model", False)), (90, 1436))


class TestEvidence(unittest.TestCase):
    def test_small_flakes_fail_most_pipelines(self) -> None:
        self.assertEqual((pass_rate(400, 0.002), pass_rate(400, 0.002, 1)), (0.449, 0.998))
        self.assertEqual(expected_minutes(400, 0.002, 18), 40.1)

    def test_a_two_point_drop_needs_thousands_of_independent_questions(self) -> None:
        self.assertEqual(questions_needed(), 2615)

    def test_pairing_removes_most_false_failures(self) -> None:
        self.assertEqual((false_failures(200), false_failures(200, paired=True)), (0.258, 0.033))


class TestBatching(unittest.TestCase):
    def test_large_releases_usually_fail_and_take_longer_to_untangle(self) -> None:
        self.assertEqual([release(n)["chance it fails"] for n in (1, 20, 60)], [0.03, 0.46, 0.84])
        self.assertEqual(release(20)["minutes to find it"], 90)


if __name__ == "__main__":
    unittest.main()
