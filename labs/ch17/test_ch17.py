from __future__ import annotations

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from ch17.tco import cheapest, compare, cost_per_busy_hour, spot, tco  # noqa: E402
from ch17.sensitivity import energy_per_answer, margin, per_gpu_month, tornado  # noqa: E402
from ch17.price import price_per_question  # noqa: E402


class TestTCO(unittest.TestCase):
    def test_the_cheapest_option_depends_on_how_busy_the_gpus_are(self) -> None:
        self.assertEqual([cheapest(4, b) for b in (150, 400, 700)], ["cloud on demand", "own, colocated", "own, colocated"])

    def test_sovereignty_leaves_two_options(self) -> None:
        self.assertEqual(compare(4, 230, sovereign=True), {"bare metal, local": 24480, "own, colocated": 15268})

    def test_owning_is_about_the_chapter_zero_estimate(self) -> None:
        self.assertEqual(round(tco("own, colocated", 4, 0) / 36), 424)

    def test_use_lowers_the_cost_of_each_busy_hour(self) -> None:
        self.assertEqual((cost_per_busy_hour("own, colocated", 4, 230), cost_per_busy_hour("own, colocated", 4, 600)), (0.46, 0.18))

    def test_egress_fees_count_against_the_cloud(self) -> None:
        self.assertGreater(tco("cloud on demand", 4, 400, egress_tb=3), tco("cloud on demand", 4, 400))

    def test_spot_pays_only_with_frequent_checkpoints(self) -> None:
        self.assertEqual((spot(10, 0.3, 5)["cost vs on demand"], spot(10, 0.3, 60)["cost vs on demand"]), (0.35, 0.4))


class TestSensitivity(unittest.TestCase):
    def test_rent_is_the_input_that_moves_the_decision_and_none_reverses_it(self) -> None:
        rows = tornado()
        self.assertEqual(rows[0], ("bare-metal rent", 3164, 15260))
        self.assertTrue(all(lo > 0 for _, lo, _ in rows))
        self.assertEqual(margin(), 9212)

    def test_a_longer_life_lowers_the_monthly_cost_despite_lower_resale(self) -> None:
        self.assertEqual([per_gpu_month(m, r) for m, r in ((24, 0.4), (36, 0.2), (48, 0.05))], [102.4, 98.7, 95.5])

    def test_batching_cuts_the_energy_in_an_answer_fivefold(self) -> None:
        self.assertEqual((energy_per_answer(1)["Wh per answer"], energy_per_answer(26)["Wh per answer"]), (0.26, 0.04))


class TestPrice(unittest.TestCase):
    def test_the_price_per_question_halves_as_volume_doubles(self) -> None:
        self.assertEqual([price_per_question(q) for q in (200_000, 400_000, 800_000)], [2.65, 1.33, 0.66])


if __name__ == "__main__":
    unittest.main()
