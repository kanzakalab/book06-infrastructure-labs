from __future__ import annotations

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from ch04.iac import DESIRED, State, drift, plan, policy, rebuild_minutes, renamed  # noqa: E402
from ch04.estate import DAY, import_blocks, lock_wait, plan_cost, reconcile  # noqa: E402
from ch04.risk import PLAN, review  # noqa: E402


class TestPlans(unittest.TestCase):
    def test_a_fresh_environment_creates_five_resources(self) -> None:
        self.assertEqual(len(plan(DESIRED, {})["create"]), 5)

    def test_a_rename_destroys_the_database_unless_it_is_moved(self) -> None:
        current, moves = renamed()
        self.assertEqual(plan(DESIRED, current)["destroy"], ["db.main"])
        self.assertEqual(plan(DESIRED, current, moves), {"create": [], "update": [], "destroy": []})

    def test_the_lock_refuses_a_second_apply(self) -> None:
        s = State()
        self.assertEqual((s.lock("imran"), s.lock("ci")), (True, False))
        s.unlock("imran")
        self.assertTrue(s.lock("ci"))


class TestGuards(unittest.TestCase):
    def test_policy_refuses_egress_and_an_unprotected_database(self) -> None:
        bad = {**DESIRED, "network.main": {"egress": "all"}, "database.main": {"encrypted": True, "deletion_protect": False}}
        self.assertEqual(policy("nilgiri", bad), ["no route to the internet in nilgiri", "databases encrypted and protected"])
        self.assertEqual(policy("nilgiri", DESIRED), [])

    def test_drift_names_the_setting_changed_by_hand(self) -> None:
        observed = {k: dict(v) for k, v in DESIRED.items()}
        observed["cluster.main"]["gpu_taint"] = False
        self.assertEqual(drift(DESIRED, observed), ["cluster.main.gpu_taint"])

    def test_the_rebuild_fits_in_an_hour_only_in_parallel(self) -> None:
        self.assertEqual((rebuild_minutes(False), rebuild_minutes(True)), (98, 58))


class TestEstate(unittest.TestCase):
    def test_a_scan_finds_what_the_code_does_not_know(self) -> None:
        r = reconcile()
        self.assertEqual((len(r["unmanaged"]), r["orphaned"], r["mismatched"]), (4, ["dns.old"], ["storage.models"]))
        self.assertEqual(len(import_blocks(r["unmanaged"])), 3)

    def test_split_state_shrinks_the_plan_and_the_blast_radius(self) -> None:
        self.assertEqual((plan_cost("data", False)["resources refreshed"], plan_cost("data", True)["resources refreshed"]), (76, 9))

    def test_split_state_removes_most_waiting_for_the_lock(self) -> None:
        self.assertEqual((lock_wait(DAY, False), lock_wait(DAY, True)), (128, 8))


class TestRisk(unittest.TestCase):
    def test_the_dangerous_lines_of_a_long_plan_come_first(self) -> None:
        rows = review(PLAN)
        self.assertEqual([(r[1], r[3]) for r in rows[:2]], [("destroys data", "database.main"), ("opens access", "firewall.edge")])
        self.assertEqual(sum(r[0] == 0 for r in rows), 33)


if __name__ == "__main__":
    unittest.main()
