from __future__ import annotations

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from ch09.postgres import failover, ivf_recall, pool, reembed_hours, split_brain  # noqa: E402
from ch09.retrieval import hit_at, hours_to_full, rankings, routed  # noqa: E402
from ch09.bloat import swap_instead, table_gb  # noqa: E402
from ch09.pool import held_by_answers, pool_size  # noqa: E402

RECALL = {p: ivf_recall(p) for p in (1, 2, 4, 8)}


class TestReplication(unittest.TestCase):
    def test_async_failover_loses_the_lag_and_sync_loses_nothing(self) -> None:
        self.assertEqual((failover("async")["lost"], failover("sync")["lost"]), (32, 0))
        self.assertGreater(failover("sync")["commit ms"], failover("async")["commit ms"])

    def test_fencing_refuses_the_old_primary(self) -> None:
        self.assertTrue(split_brain(False)["conflicting write accepted"])
        self.assertEqual(split_brain(True), {"fenced": True, "conflicting write accepted": False, "rows": 1})


class TestVectors(unittest.TestCase):
    def test_recall_rises_with_probes(self) -> None:
        self.assertEqual(RECALL, {1: 0.6, 2: 0.797, 4: 0.93, 8: 0.983})


class TestOperations(unittest.TestCase):
    def test_a_pooler_keeps_connections_under_the_limit(self) -> None:
        self.assertEqual((pool(30, 10)["refused"], pool(30, 10, pooler=True)["refused"]), (100, 0))

    def test_reembedding_time_divides_by_gpus(self) -> None:
        self.assertEqual((reembed_hours(120_000), reembed_hours(120_000, gpus=4)), (8.0, 2.0))


class TestRetrieval(unittest.TestCase):
    def test_vectors_miss_circular_numbers_and_fusion_finds_them(self) -> None:
        ident = [r for r in rankings() if r[0] == "identifier"]
        self.assertEqual(hit_at(ident), {"keyword": 1.0, "vector": 0.02, "fused": 0.97})

    def test_fusing_everything_hurts_paraphrases_and_routing_avoids_it(self) -> None:
        para = [r for r in rankings() if r[0] == "paraphrase"]
        self.assertEqual((hit_at(para)["vector"], hit_at(para)["fused"]), (0.9, 0.59))
        self.assertGreater(routed(rankings()), hit_at(rankings())["fused"])

    def test_a_stopped_replica_fills_the_disk_unless_its_slot_is_capped(self) -> None:
        self.assertEqual(hours_to_full(300, 22)["primary disk full after h"], 13.6)
        self.assertEqual(hours_to_full(300, 22, 120), {"primary disk full after h": None, "replica rebuild needed after h": 5.5})


class TestBloat(unittest.TestCase):
    def test_rewrites_bloat_the_table_unless_vacuum_keeps_up_or_the_table_is_swapped(self) -> None:
        self.assertEqual((table_gb()["table gb"], table_gb(vacuum_keeps_up=0.95)["table gb"]), (14.65, 3.85))
        self.assertEqual(swap_instead(), {"peak gb": 7.32, "after gb": 3.66})


class TestPool(unittest.TestCase):
    def test_holding_a_connection_for_a_whole_answer_needs_every_conversation_connected(self) -> None:
        self.assertEqual(pool_size(400, 8), 5)
        self.assertEqual((held_by_answers(), held_by_answers(hold_whole_answer=False)), (55, 0.12))


if __name__ == "__main__":
    unittest.main()
