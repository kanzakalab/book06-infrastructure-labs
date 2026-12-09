from __future__ import annotations

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from ch00.sovereign import (audit, batching, crossover, downtime, gpus_for, kv_mb_per_token,  # noqa: E402
                            knee, minutes_to_throttle, monthly_own, outages, power, sequences, weights_gb)
from ch00.nearby import SITES, first_token_ms  # noqa: E402


class TestResidency(unittest.TestCase):
    def test_nine_flows_carry_text_abroad_and_three_carry_metadata(self) -> None:
        a = audit()
        self.assertEqual((a["flows"], a["carry text abroad"], a["carry only metadata abroad"]), (13, 9, 3))

    def test_the_model_providers_are_among_what_must_come_home(self) -> None:
        self.assertIn("primary model provider", audit()["receivers to bring home"])
        self.assertEqual(len(audit()["receivers to bring home"]), 12)


class TestMemory(unittest.TestCase):
    def test_weights_scale_with_bits(self) -> None:
        self.assertEqual((weights_gb("open-8b", 16), weights_gb("open-8b", 8), weights_gb("open-70b", 4)), (16.0, 8.0, 35.0))

    def test_kv_cache_per_token(self) -> None:
        self.assertEqual((kv_mb_per_token("open-8b"), kv_mb_per_token("open-70b")), (0.131, 0.328))

    def test_quantising_weights_more_than_doubles_the_conversations_that_fit(self) -> None:
        self.assertEqual((sequences("open-8b", 16, 24), sequences("open-8b", 8, 24)), (11, 26))

    def test_a_large_model_does_not_fit_a_small_gpu_at_all(self) -> None:
        self.assertEqual((sequences("open-70b", 4, 24), sequences("open-70b", 4, 48)), (0, 8))


class TestThroughput(unittest.TestCase):
    def test_batching_trades_each_users_speed_for_total_throughput(self) -> None:
        rows = {r["batch"]: r for r in batching()}
        self.assertLess(rows[1]["tokens per second"] * 20, rows[128]["tokens per second"])
        self.assertGreater(rows[1]["per user"], 4 * rows[128]["per user"])

    def test_the_knee_for_twenty_tokens_a_second(self) -> None:
        self.assertEqual(knee(), 50)

    def test_the_bank_needs_three_gpus_and_a_spare(self) -> None:
        self.assertEqual(gpus_for(5, 300, 26), {"seconds per answer": 10.7, "concurrent answers": 53.4,
                                                 "gpus for load": 3, "gpus with a spare": 4})


class TestPowerAndCost(unittest.TestCase):
    def test_four_gpus_and_two_servers(self) -> None:
        self.assertEqual(power(4), {"it kw": 3.0, "facility kw": 4.8, "heat btu per hour": 10236})

    def test_batteries_alone_lose_hours_and_a_generator_none(self) -> None:
        ev = outages()
        self.assertGreater(downtime(ev, 40, False), 600)
        self.assertEqual(downtime(ev, 40, True), 0)

    def test_without_cooling_gpus_throttle_before_the_batteries_run_out(self) -> None:
        self.assertLess(minutes_to_throttle(), 40)

    def test_owning_breaks_even_only_at_high_volume(self) -> None:
        self.assertEqual((monthly_own(), crossover()), (390_361, 1_561_444))


class TestNearby(unittest.TestCase):
    def test_moving_home_cuts_travel_from_half_the_wait_to_a_twelfth(self) -> None:
        abroad, home = first_token_ms(*SITES["region abroad"]), first_token_ms(*SITES["Dhaka cage"])
        self.assertEqual((abroad["first token ms"], home["first token ms"]), (772, 433))
        self.assertEqual((abroad["share spent travelling"], home["share spent travelling"]), (0.48, 0.08))


if __name__ == "__main__":
    unittest.main()
