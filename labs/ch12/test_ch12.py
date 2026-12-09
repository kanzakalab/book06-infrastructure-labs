from __future__ import annotations

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from ch12.recovery import EVENTS, drill, index_route, objectives, pitr, verify_backups  # noqa: E402
from ch12.resilience import KEYS, clean_points, expected_downtime, readable_after  # noqa: E402
from ch12.window import copy_hours, reseed_days  # noqa: E402


class TestObjectives(unittest.TestCase):
    def test_only_kafka_has_no_recovery_point(self) -> None:
        o = objectives()
        self.assertEqual([k for k, v in o.items() if v], ["kafka"])

    def test_point_in_time_recovery_stops_before_the_mistake(self) -> None:
        self.assertEqual(pitr(EVENTS, 31)[-1], "fee table revised")
        self.assertNotIn("DELETE all circulars of type fee (mistake)", pitr(EVENTS, 31))

    def test_restore_the_index_unless_its_source_changed(self) -> None:
        self.assertEqual((index_route(1_200_000)["choose"], index_route(1_200_000, source_changed=True)["choose"]),
                         ("restore", "re-embed"))


class TestDrill(unittest.TestCase):
    def test_a_weekly_sample_can_miss_a_corrupt_backup(self) -> None:
        self.assertEqual(verify_backups(), {"corrupt": 1, "found by sampling": 0, "known good": 5})

    def test_the_first_drill_is_blocked_by_two_steps(self) -> None:
        self.assertEqual(drill(False)["blocked by"], ["weights into node caches", "bank link to second site"])

    def test_after_fixes_the_drill_finishes_inside_four_hours(self) -> None:
        r = drill(True)
        self.assertEqual((r["finished"], r["minutes"]), (True, 133))
        self.assertLess(r["minutes"], 240)


class TestResilience(unittest.TestCase):
    def test_only_locked_backups_older_than_the_dwell_time_help(self) -> None:
        self.assertEqual(clean_points(60, 9, 30, False), [])
        self.assertEqual(clean_points(60, 9, 30, True)[-1], 50)
        self.assertEqual(clean_points(60, 9, 7, True), [])

    def test_waiting_a_little_before_failover_lowers_downtime_and_waiting_long_breaks_the_objective(self) -> None:
        self.assertEqual(expected_downtime(0)["mean min"], 84.8)
        self.assertEqual(expected_downtime(20), {"mean min": 56.1, "outages over the objective": 0})
        self.assertEqual(expected_downtime(240)["outages over the objective"], 209)

    def test_a_key_kept_only_at_the_lost_site_makes_its_backups_unreadable(self) -> None:
        self.assertEqual([k for k, ok in readable_after("dhaka").items() if not ok], ["documents", "index snapshots"])
        fixed = {**KEYS, "store-key": {"dhaka-hsm", "chattogram-hsm"}}
        self.assertTrue(all(readable_after("dhaka", keys=fixed).values()))


class TestWindow(unittest.TestCase):
    def test_only_incremental_copies_fit_a_slow_link_and_a_first_fill_takes_nights(self) -> None:
        self.assertFalse(copy_hours(100, incremental=False)["fits the window"])
        self.assertTrue(copy_hours(100)["fits the window"])
        self.assertEqual((reseed_days(100), reseed_days(1000)), (4.1, 0.4))


if __name__ == "__main__":
    unittest.main()
