from __future__ import annotations

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from ch01.profile import (autoscale, busy_share, cut, open_connections, probe_outcome, requests,  # noqa: E402
                          restarts_in, shape, start_seconds)
from ch01.idle import night, owned_vs_rented_saving  # noqa: E402
from ch01.utilisation import gauges  # noqa: E402

R = requests()


class TestRequests(unittest.TestCase):
    def test_streams_are_a_fifth_of_requests_and_hundreds_of_times_longer(self) -> None:
        s = shape(R)
        self.assertEqual((s["api"]["share"], s["stream"]["share"]), (0.8, 0.2))
        self.assertGreater(s["stream"]["p50"], 300 * s["api"]["p50"])

    def test_default_timeouts_cut_streams(self) -> None:
        self.assertEqual((cut(R, 30, None), cut(R, 60, None), cut(R, None, 30)), (506, 24, 212))

    def test_timeouts_set_for_streams_cut_none(self) -> None:
        self.assertEqual(cut(R, 300, 60), 0)

    def test_streams_hold_almost_every_open_connection(self) -> None:
        c = open_connections(R, 100)
        self.assertGreater(c["stream"], 50 * c["api"])


class TestScalingAndStarts(unittest.TestCase):
    def test_cpu_never_scales_a_gpu_bound_service(self) -> None:
        self.assertEqual(autoscale("cpu")["peak pods"], 2)

    def test_queue_depth_scales_and_cuts_the_wait(self) -> None:
        cpu, q = autoscale("cpu"), autoscale("queue")
        self.assertGreater(q["peak pods"], 2)
        self.assertLess(q["worst wait s"] * 10, cpu["worst wait s"])

    def test_start_times_for_three_packagings(self) -> None:
        self.assertEqual((start_seconds(19.0, 8.0, True), start_seconds(1.2, 8.0, False), start_seconds(1.2, 8.0, True)),
                         (176.0, 97.6, 33.6))

    def test_a_default_probe_kills_a_slow_start_and_a_startup_probe_does_not(self) -> None:
        self.assertEqual((probe_outcome(176.0), probe_outcome(176.0, startup_budget=600)), ("restarted", "ready"))
        self.assertEqual(restarts_in(60, 176.0), 90)

    def test_gpus_are_busy_a_third_of_the_day(self) -> None:
        self.assertEqual(busy_share(), {"gpu hours paid": 96, "gpu hours busy": 30.8, "busy share": 0.32})


class TestIdle(unittest.TestCase):
    def test_scaling_owned_gpus_to_zero_saves_little_and_costs_the_first_question(self) -> None:
        self.assertEqual((night("zero")["taka saved a month"], night("zero")["first question waits s"]), (1685, 98.0))
        self.assertEqual(night("floor")["first question waits s"], 0.0)
        self.assertGreater(owned_vs_rented_saving(3)["rented by the hour, taka a month"], 300 * owned_vs_rented_saving(3)["owned, taka a month"])


class TestUtilisation(unittest.TestCase):
    def test_reported_utilisation_is_full_at_a_twentieth_of_the_throughput(self) -> None:
        g = gauges(1)
        self.assertEqual((g["reported utilisation"], g["share of knee throughput"]), (0.98, 0.05))


if __name__ == "__main__":
    unittest.main()
