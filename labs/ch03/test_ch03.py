from __future__ import annotations

import json
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from ch03.kube import MANIFEST, careless, check, desired, drain_node, oom, place, rollout  # noqa: E402
from ch03.resilience import NODES, PODS, evict, qos, spread, worst_case  # noqa: E402
from ch03.quota import MORNING, admit as admit_pods  # noqa: E402


class TestDeployment(unittest.TestCase):
    def test_the_bench_deployment_breaks_eight_rules(self) -> None:
        self.assertEqual(len(check(careless())), 8)

    def test_the_final_deployment_breaks_none(self) -> None:
        self.assertEqual(check(json.loads(MANIFEST.read_text())), [])


class TestBehaviour(unittest.TestCase):
    def test_only_drain_with_a_long_grace_cuts_no_stream(self) -> None:
        self.assertEqual([rollout(d, g)["streams cut"] for d, g in ((False, 30), (False, 330), (True, 30), (True, 330))],
                         [54, 5, 11, 0])

    def test_a_tight_memory_limit_kills_under_load(self) -> None:
        self.assertEqual((oom(20), oom(24)), (34, None))

    def test_a_taint_keeps_cpu_pods_off_gpu_nodes(self) -> None:
        pods = ["model"] * 4 + ["api"] * 6 + ["worker"] * 6
        self.assertEqual((place(pods, False)["cpu pods on gpu nodes"], place(pods, True)["cpu pods on gpu nodes"]), (4, 0))

    def test_a_budget_keeps_two_serving_during_a_drain(self) -> None:
        self.assertEqual(drain_node(2, 3, None)["left serving"], 1)
        self.assertEqual(drain_node(2, 3, 2), {"evicted now": 1, "left serving": 2, "waiting": 1})

    def test_replicas_follow_the_queue_within_the_gpus(self) -> None:
        self.assertEqual([desired(2, q) for q in (30, 90, 400)], [2, 4, 4])


class TestResilience(unittest.TestCase):
    def test_packing_loses_everything_with_one_node(self) -> None:
        self.assertEqual(set(worst_case(spread("packed"))["one node lost"].values()), {0})

    def test_spreading_cannot_use_a_feed_the_hardware_lacks(self) -> None:
        self.assertEqual(worst_case(spread("feed"))["one feed lost"]["api"], 0)
        recabled = {**NODES, "c2": {"feed": "B", "gpu": False}}
        self.assertEqual(set(worst_case(spread("feed", recabled), recabled)["one feed lost"].values()), {1})

    def test_best_effort_goes_first_then_the_pod_furthest_over_its_request(self) -> None:
        self.assertEqual([qos(r, lim) for _, r, lim, _ in PODS][:3], ["Guaranteed", "Guaranteed", "Burstable"])
        self.assertEqual(evict(), ["debug-shell", "report-job"])


class TestQuota(unittest.TestCase):
    def test_a_quota_keeps_the_bench_from_taking_productions_gpu(self) -> None:
        self.assertEqual(admit_pods(MORNING, None)["refused"], ["production/model-3"])
        self.assertEqual(admit_pods(MORNING)["refused"], ["bench/experiment-2"])


if __name__ == "__main__":
    unittest.main()
