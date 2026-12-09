from __future__ import annotations

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from ch05.gitops import (REPO_FILES, apply_order, hand_change, in_window, plaintext_secrets, promote,  # noqa: E402
                         rollback_minutes)
from ch05.fleet import generate, merge_to_running, minors_behind, skew, stale_alarm  # noqa: E402
from ch05.prune import AFTER_MOVE, sync  # noqa: E402


class TestReconcile(unittest.TestCase):
    def test_a_hand_change_is_reverted_at_the_next_sync(self) -> None:
        self.assertEqual(hand_change(), {"edited at": 4, "reverted at": 6, "survived minutes": 2})

    def test_waves_apply_everything_in_a_working_order(self) -> None:
        self.assertEqual(len(apply_order(False)), 5)
        self.assertEqual(apply_order(True), [])


class TestPromotion(unittest.TestCase):
    def test_production_takes_only_what_ran_healthy_in_staging(self) -> None:
        self.assertEqual([promote(v, e) for v, e in (("5.2.0", "prod"), ("5.1.1", "prod"), ("5.3.0", "staging"))],
                         ["refused: 5.2.0 never ran in staging", "accepted", "refused: 5.3.0 never ran in dev"])

    def test_only_the_plain_secret_is_flagged(self) -> None:
        self.assertEqual(plaintext_secrets(REPO_FILES), ["dev/debug.yaml"])

    def test_change_windows_and_audit_week(self) -> None:
        self.assertEqual([in_window("Tue", 11), in_window("Tue", 21), in_window("Sat", 11),
                          in_window("Tue", 21, audit_week=True), in_window("Tue", 11, emergency=True, audit_week=True)],
                         [False, True, True, False, True])

    def test_reverting_a_commit_is_the_fast_way_back(self) -> None:
        self.assertEqual((rollback_minutes("git revert"), rollback_minutes("by hand")), (25, 45))


class TestFleet(unittest.TestCase):
    def test_environments_differ_only_where_they_say_so(self) -> None:
        g = generate()
        self.assertEqual((g["nilgiri"]["replicas"], g["nilgiri"]["log level"], g["dev"]["prompt pointer"]), (4, "info", "latest"))

    def test_the_skew_report_names_what_lags(self) -> None:
        self.assertEqual(skew()["bench"], ["api", "model-server"])
        self.assertEqual(minors_behind(), {"dev": 0, "nilgiri": 1, "bench": 2})

    def test_an_unreachable_repository_delays_changes_but_raises_an_alarm(self) -> None:
        self.assertEqual((merge_to_running([1, 14, 40]), merge_to_running([1, 14, 40], outage=(10, 100))), ([7, 3, 7], [7, 90, 64]))
        self.assertEqual((stale_alarm((10, 100)), stale_alarm((10, 25))), (40, None))


class TestPrune(unittest.TestCase):
    def test_pruning_deletes_data_volumes_unless_they_are_marked_to_keep(self) -> None:
        self.assertIn("volume/postgres-data", sync(AFTER_MOVE, respect_keep=False)["deleted"])
        self.assertEqual(sync(AFTER_MOVE), {"deleted": ["configmap/old-prompt"],
                                            "kept, reported": ["volume/model-cache", "volume/postgres-data"]})


if __name__ == "__main__":
    unittest.main()
