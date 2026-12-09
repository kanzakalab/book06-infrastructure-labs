from __future__ import annotations

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from ch08.zerotrust import ALLOW, ATTEMPTS, FLOWS, authorise, egress, evaluate, mesh_cost  # noqa: E402
from ch08.credentials import EVENTS, chain, exposure_hours, grace_minutes, verify  # noqa: E402
from ch08.breakglass import REQUESTS, active_at, grants  # noqa: E402
from ch08.canary import DAY, GOOD, run as canary_run  # noqa: E402


class TestPolicies(unittest.TestCase):
    def test_default_allow_permits_every_flow(self) -> None:
        self.assertEqual(evaluate(FLOWS, ALLOW, False)["denied"], [])

    def test_default_deny_stops_the_three_unintended_flows(self) -> None:
        self.assertEqual(evaluate(FLOWS, ALLOW, True)["denied"], ["answer/answering -> model/server",
                                                                  "agent/tools -> data/postgres",
                                                                  "data/postgres -> answer/answering"])


class TestIdentity(unittest.TestCase):
    def test_an_address_trusts_whoever_holds_it_now(self) -> None:
        self.assertTrue(authorise(None, "10.0.4.17", "address"))

    def test_identity_trusts_only_the_certificate(self) -> None:
        self.assertFalse(authorise(None, "10.0.4.17", "identity"))
        self.assertTrue(authorise("spiffe://cage/answer/answering", "10.0.9.3", "identity"))


class TestEgress(unittest.TestCase):
    def test_the_allowlist_reaches_two_names_and_blocks_the_lookalike(self) -> None:
        r = egress(ATTEMPTS, "allowlist")
        self.assertEqual(r["reached"], ["fee-api.nilgiri.internal", "circulars.nilgiri.internal"])
        self.assertIn("fee-api.nilgiri.internal.attacker.example", r["blocked"])

    def test_open_egress_reaches_everything(self) -> None:
        self.assertEqual(len(egress(ATTEMPTS, "open")["reached"]), 6)

    def test_a_mesh_costs_memory_and_milliseconds(self) -> None:
        self.assertEqual(mesh_cost(40), {"memory gb": 2.4, "added ms per request": 4.5})


class TestCredentials(unittest.TestCase):
    def test_short_lifetimes_shrink_what_a_leak_is_worth(self) -> None:
        self.assertEqual([exposure_hours(h, 72) for h in (90 * 24, 24, 1)], [70.8, 12.0, 0.5])
        self.assertEqual(grace_minutes(60), 30.0)

    def test_a_changed_record_breaks_the_chain(self) -> None:
        log = chain(EVENTS)
        edited = [dict(r) for r in log]
        edited[1] = {**edited[1], "entry": {**edited[1]["entry"], "decision": "allow"}}
        self.assertEqual((verify(log), verify(edited)), ("ok", "broken at record 1"))

    def test_only_an_anchor_reveals_a_shortened_log(self) -> None:
        log = chain(EVENTS)
        self.assertEqual(verify(log[:-1]), "ok")
        self.assertTrue(verify(log[:-1], log[-1]["hash"]).startswith("anchored head missing"))


class TestBreakGlass(unittest.TestCase):
    def test_access_needs_another_approver_a_ticket_and_a_short_window(self) -> None:
        g = grants(REQUESTS)
        self.assertEqual([r["problems"] for r in g], [[], ["self-approved"], ["no ticket"], ["too long"]])
        self.assertEqual((active_at(30, g, REQUESTS), active_at(90, g, REQUESTS)), (["imran"], []))


class TestCanary(unittest.TestCase):
    def test_the_hourly_canary_finds_a_fallen_wall_within_the_hour(self) -> None:
        self.assertEqual(canary_run(24, DAY), {"wall fell at hour": 14, "alarm at hour": 14})
        self.assertIsNone(canary_run(24, [GOOD] * 24)["alarm at hour"])


if __name__ == "__main__":
    unittest.main()
