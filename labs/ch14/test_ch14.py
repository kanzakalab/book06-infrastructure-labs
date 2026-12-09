from __future__ import annotations

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from ch14.parallel import bubble, fits, hot_experts, moe, tensor_parallel  # noqa: E402
from ch14.judge import agreement, group_up, judged_per_night, max_batch  # noqa: E402
from ch14.precision import options  # noqa: E402
from ch14.routing import routed  # noqa: E402


class TestTensorParallel(unittest.TestCase):
    def test_fast_links_scale_almost_linearly(self) -> None:
        self.assertEqual([tensor_parallel(g, "nvlink")["speed-up"] for g in (1, 2, 4)], [1.0, 1.97, 3.84])

    def test_pcie_scales_worse_and_a_network_hop_is_slower_than_one_gpu(self) -> None:
        self.assertEqual([tensor_parallel(g, "pcie")["speed-up"] for g in (1, 2, 4)], [1.0, 1.71, 2.65])
        self.assertLess(tensor_parallel(4, "network")["speed-up"], 1.0)


class TestFitting(unittest.TestCase):
    def test_a_large_model_needs_two_gpus(self) -> None:
        self.assertEqual([fits(70, 4, g)["fits"] for g in (1, 2, 4)], [False, True, True])

    def test_more_microbatches_shrink_the_bubble(self) -> None:
        self.assertEqual((bubble(4, 4), bubble(4, 16)), (0.43, 0.16))

    def test_experts_cost_memory_of_the_whole_and_compute_of_the_part(self) -> None:
        self.assertEqual(moe(47, 13), {"memory gb": 47.0, "compute like a dense model of": 13})

    def test_a_hot_expert_wastes_almost_half_of_each_step(self) -> None:
        self.assertEqual(hot_experts([46, 18, 18, 18]), {"busiest / mean": 1.84, "time lost": 0.46})


class TestJudge(unittest.TestCase):
    def test_a_split_model_is_down_when_any_gpu_is(self) -> None:
        self.assertEqual([group_up(n) for n in (1, 2, 4)], [0.995, 0.99, 0.9801])

    def test_the_cache_caps_the_nights_batch(self) -> None:
        self.assertEqual(max_batch(), 19)
        self.assertEqual(judged_per_night(19)["verdicts"], 38546)
        self.assertFalse(judged_per_night(64)["fits"])

    def test_kappa_sees_through_a_judge_that_always_says_fine(self) -> None:
        self.assertEqual(agreement(18, 22, 6, 154)["kappa"], 0.49)
        self.assertEqual(agreement(21, 7, 4, 168)["kappa"], 0.76)
        self.assertEqual((agreement(0, 0, 24, 176)["agreement"], agreement(0, 0, 24, 176)["kappa"]), (0.88, 0.0))


class TestPrecision(unittest.TestCase):
    def test_four_bits_halve_the_gpus_for_a_point_and_a_half(self) -> None:
        o = {r["bits"]: r for r in options()}
        self.assertEqual((o[16]["gpus"], o[8]["gpus"], o[4]["gpus"]), (8, 4, 2))
        self.assertAlmostEqual(o[16]["hardest-slice score"] - o[4]["hardest-slice score"], 0.02)


class TestRouting(unittest.TestCase):
    def test_routing_fits_but_misses_a_fifth_of_hard_questions(self) -> None:
        r = routed()
        self.assertEqual((r["concurrent on large"], r["fits two GPUs"], r["hard questions missed per s"]), (16.8, True, 0.12))


if __name__ == "__main__":
    unittest.main()
