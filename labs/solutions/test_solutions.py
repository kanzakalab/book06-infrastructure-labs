from __future__ import annotations

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
sys.path.insert(0, str(Path(__file__).resolve().parent))

from s00_prefill import gpus, tipping_prompt  # noqa: E402
from s01_heartbeat import with_heartbeat  # noqa: E402
from s02_readonly import FINAL_SPEC, lint_more  # noqa: E402
from s03_scale_down import QUEUE, run  # noqa: E402
from s04_backup_policy import DESIRED, policy_more  # noqa: E402
from s05_holidays import window  # noqa: E402
from s06_guardrail import watch  # noqa: E402
from s08_wildcard import through  # noqa: E402
from s10_dead_letter import consume  # noqa: E402
from s12_nightly import first_found  # noqa: E402
from s13_language_speedup import by_language  # noqa: E402
from s14_copies import compare  # noqa: E402
from s16_auto_shed import automatic  # noqa: E402
from s17_leaving import with_exit  # noqa: E402

from s03_budget_rule import DEPLOYMENTS, budget_rule  # noqa: E402
from s06_stale_eval import deployable_fresh  # noqa: E402
from s07_reconnect import reconnecting  # noqa: E402
from s10_lag import lag  # noqa: E402
from s11_peers import peer_fan_out  # noqa: E402
from s12_failback import critical_path, frozen_if_terraform_first  # noqa: E402
from s16_stock import stock_cost  # noqa: E402
from s17_price_rise import crossover  # noqa: E402
from s18_supply import gate as supply_gate  # noqa: E402


class TestSolutions(unittest.TestCase):
    def test_prefill_leaves_the_count_until_questions_grow(self) -> None:
        self.assertTrue(gpus(prompt_tokens=0)["gpus with a spare"] == gpus()["gpus with a spare"] == 4)
        self.assertTrue(gpus(prompt_tokens=tipping_prompt())["gpus with a spare"] == 5)

    def test_heartbeat_cuts_nothing(self) -> None:
        self.assertTrue(with_heartbeat() == {"idle 30 without": 212, "idle 30 with": 0})

    def test_readonly_root_required(self) -> None:
        self.assertTrue(lint_more(FINAL_SPEC) == ["root file system writable"])
        self.assertTrue(lint_more({**FINAL_SPEC, "read_only_root": True}) == [])

    def test_scale_down_delay_stops_flapping(self) -> None:
        flips = lambda xs: sum(a != b for a, b in zip(xs, xs[1:]))  # noqa: E731
        self.assertTrue(flips(run(QUEUE, 0)) == 3 and flips(run(QUEUE, 15)) == 1)

    def test_backup_policy(self) -> None:
        self.assertTrue(len(policy_more("nilgiri", DESIRED)) == 2)

    def test_holiday_is_closed(self) -> None:
        self.assertTrue(window("Wed", 11, "12-16") and not window("Wed", 11, "12-17"))

    def test_guardrail_reverts_on_sustained_rise_only(self) -> None:
        self.assertTrue(watch([0.05, 0.06, 0.11, 0.12, 0.13, 0.12], 0.05) == 4)
        self.assertTrue(watch([0.05, 0.09, 0.05, 0.06], 0.05) is None)

    def test_wildcard_lets_lookalike_through(self) -> None:
        self.assertTrue("fee-api.nilgiri.internal.attacker.example" in through(["fee-api.nilgiri.internal*"]))
        self.assertTrue(len(through(["fee-api.nilgiri.internal", "circulars.nilgiri.internal"])) == 2)

    def test_dead_letter(self) -> None:
        self.assertTrue(consume([{"doc": 1, "version": 1}, {"version": 2}])["dead letters"] == 1)

    def test_nightly_restore_finds_it_first_night(self) -> None:
        self.assertTrue(first_found() == 11 and first_found(nightly=False) > 11)

    def test_language_mix_speedup(self) -> None:
        self.assertTrue(by_language()["mix"] == 1.81)

    def test_copies_beat_split_for_throughput(self) -> None:
        self.assertTrue(compare()["four copies, conversations at the knee"] == 192)

    def test_automatic_shedding_buys_time(self) -> None:
        self.assertTrue(automatic() == 48)

    def test_exit_cost_keeps_own_cheapest(self) -> None:
        self.assertTrue(with_exit()["cheapest"] == "own, colocated")

    def test_user_facing_deployments_need_a_budget(self) -> None:
        self.assertEqual(budget_rule(DEPLOYMENTS, [{"selector": "app=model-server", "min_available": 1}]),
                         ["api: user-facing with no disruption budget"])

    def test_a_stale_evaluation_is_refused(self) -> None:
        import hashlib
        import json
        body = {"kind": "prompt", "inputs": {"prompt": "2.6"}, "gate": "passed", "evaluated_at": 10}
        rec = {**body, "hash": hashlib.sha256(json.dumps(body, sort_keys=True).encode()).hexdigest()[:12]}
        self.assertEqual(deployable_fresh(rec, 5), "deployable")
        self.assertTrue(deployable_fresh(rec, 12).startswith("refused"))

    def test_reconnecting_clients_spread_after_one_round(self) -> None:
        h = reconnecting()
        self.assertEqual((h[0], h[1]), ([1500, 1500, 0], [1000, 1000, 1000]))

    def test_lag_names_the_slow_partition(self) -> None:
        self.assertEqual(lag({0: 1200, 2: 1640}, {0: 1195, 2: 1190})[2]["minutes behind"], 15.0)

    def test_peers_make_fan_out_grow_with_the_log_of_nodes(self) -> None:
        self.assertEqual([peer_fan_out(n, 8, 10, 10) for n in (4, 16, 64)], [19.2, 32.0, 44.8])

    def test_freezing_writes_late_shortens_the_freeze(self) -> None:
        self.assertEqual((critical_path(), frozen_if_terraform_first()),
                         ({"minutes": 128, "writes frozen for": 128}, {"minutes": 133, "writes frozen for": 75}))

    def test_one_spare_buys_most_of_the_protection(self) -> None:
        self.assertEqual([r["spares"] for r in stock_cost()], [0, 1, 1])

    def test_rising_rents_bring_the_crossover_down(self) -> None:
        self.assertEqual((crossover(), crossover(0.2)), (230, 190))

    def test_a_failed_supply_or_lost_data_blocks_the_release(self) -> None:
        self.assertEqual(supply_gate({"a": True}, 0), "ship")
        self.assertTrue(supply_gate({"a": False}, 1).startswith("do not ship"))
