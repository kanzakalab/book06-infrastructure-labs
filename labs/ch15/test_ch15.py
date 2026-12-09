from __future__ import annotations

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from ch15.gpuplatform import STACK, day, node_ready, share, transition  # noqa: E402
from ch15.fleet import JOBS, schedule, score, upgrade_plan  # noqa: E402
from ch15.compat import compatible  # noqa: E402


class TestNodesAndSlices(unittest.TestCase):
    def test_a_gated_node_waits_for_its_whole_stack(self) -> None:
        self.assertEqual((node_ready(["driver"], False), node_ready(["driver"], True), node_ready(STACK, True)),
                         (True, False, True))

    def test_time_slicing_crashes_everyone_and_partitions_only_the_one_too_big(self) -> None:
        self.assertEqual((share("time slicing", [14, 12])["crashed"], share("partitions", [10, 14])["crashed"]), (["all"], [1]))


class TestSharing(unittest.TestCase):
    def test_without_priority_batch_work_starves_the_morning(self) -> None:
        self.assertEqual(day(False)["serving gpu-hours short"], 4)

    def test_with_priority_serving_is_never_short_and_the_long_job_waits(self) -> None:
        r = day(True)
        self.assertEqual(r["serving gpu-hours short"], 0)
        self.assertNotIn("tuning experiment", r["finished"])


class TestRegistry(unittest.TestCase):
    def test_lifecycle_rules(self) -> None:
        m = {"name": "v3", "state": "staging", "gate passed": False}
        self.assertEqual(transition(m, "production", "v2"), "refused: no passed gate record")
        m["gate passed"] = True
        self.assertEqual(transition(m, "production", "v2"), "production")
        self.assertEqual(transition({"name": "v2", "state": "deprecated"}, "retired", "v2"),
                         "refused: still the production model")


class TestFleet(unittest.TestCase):
    def test_a_rising_count_cordons_earlier_and_a_low_ceiling_cries_wolf(self) -> None:
        self.assertEqual(score()["caught on day"], {"g1-1": 3, "g2-1": 6})
        self.assertEqual(score(rising_days=99)["caught on day"]["g1-1"], 5)
        self.assertEqual(score(rising_days=99, ceiling=3)["false alarms"], ["spare"])

    def test_upgrading_by_day_leaves_serving_short_and_by_night_does_not(self) -> None:
        self.assertEqual(upgrade_plan(10)["hours short"], [10, 11, 12])
        self.assertEqual(upgrade_plan(1), {"finished at": "03:20", "hours short": []})

    def test_without_gang_scheduling_two_jobs_hold_half_each_for_ever(self) -> None:
        self.assertEqual(schedule(JOBS, gang=False)["holding"], {"tuning-a": 1, "tuning-b": 1})
        self.assertEqual(schedule(JOBS)["finished"], {"tuning-a": 120, "tuning-b": 210})


class TestCompat(unittest.TestCase):
    def test_images_needing_a_newer_driver_are_kept_off_the_older_pool(self) -> None:
        self.assertEqual(len(compatible()), 2)
        pinned = {"model-server:6.3": ["gpu-a", "gpu-b"], "engine:2.1": ["gpu-a"], "embedder:1.4": ["gpu-a", "gpu-b"], "judge:1.0": ["gpu-a"]}
        self.assertEqual(compatible(placement=pinned), [])


if __name__ == "__main__":
    unittest.main()
