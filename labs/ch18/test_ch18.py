from __future__ import annotations

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from ch04.iac import DESIRED  # noqa: E402
from ch18.release import checks, decision  # noqa: E402
from ch18.operations import budget, burn_rate, coverage, operational  # noqa: E402


class TestRelease(unittest.TestCase):
    def test_every_check_passes_for_v6(self) -> None:
        r = checks()
        self.assertEqual((len(r), decision(r)), (13, "ship"))

    def test_asynchronous_replication_blocks(self) -> None:
        self.assertEqual(decision(checks("async")), "do not ship: failover loses no writes")

    def test_a_hand_change_blocks(self) -> None:
        hand = {k: dict(v) for k, v in DESIRED.items()}
        hand["cluster.main"]["gpu_taint"] = False
        self.assertEqual(decision(checks(observed=hand)), "do not ship: infrastructure policy, no drift")


class TestOperations(unittest.TestCase):
    def test_every_operational_check_passes(self) -> None:
        results = operational()
        self.assertEqual(len(results), 9)
        self.assertEqual([n for n, ok in results if not ok], [])

    def test_the_year_used_a_quarter_of_its_budget(self) -> None:
        self.assertEqual(budget(), {"allowed min": 749, "used min": 191, "left min": 558, "availability": 0.9987})
        self.assertEqual(burn_rate(51, 8), 21.2)

    def test_two_alerts_have_no_runbook(self) -> None:
        self.assertEqual(coverage(), {"alerts without a runbook": ["judge kappa falling", "store bandwidth for serving"],
                                      "runbooks for no alert": ["old disk alarm"]})


if __name__ == "__main__":
    unittest.main()
