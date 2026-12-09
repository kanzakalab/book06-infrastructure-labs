from __future__ import annotations

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from ch10.pipelines import V1, V2, V3, backfill, by_partition, compatible, consume, truth, week  # noqa: E402
from ch10.flow import compacted, history, lag_minutes, morning, rebuild_minutes, split_key, uploads  # noqa: E402
from ch10.embedder import embed  # noqa: E402

EV = week()


class TestDelivery(unittest.TestCase):
    def test_the_week(self) -> None:
        self.assertEqual((len(EV), len(truth(EV))), (2500, 281))

    def test_appending_under_redelivery_duplicates(self) -> None:
        self.assertEqual(consume(EV, False), {"documents": 3997, "matches source": False})

    def test_upserting_by_version_matches_the_source_despite_crashes(self) -> None:
        self.assertEqual(consume(EV, True), {"documents": 281, "matches source": True})

    def test_ordering_holds_only_when_partitioned_by_document(self) -> None:
        self.assertEqual((by_partition(EV, 6, False), by_partition(EV, 6, True)), (False, True))


class TestEvolution(unittest.TestCase):
    def test_adding_an_optional_field_is_compatible_and_renaming_is_not(self) -> None:
        self.assertEqual((compatible(V1, V2), compatible(V1, V3)), ([], ["removed text", "new required body"]))

    def test_a_backfill_above_spare_capacity_delays_live_changes(self) -> None:
        self.assertEqual([backfill(r)["worst live lag minutes"] for r in (600, 1000, 1400)], [0.0, 0.0, 20.0])


class TestFlow(unittest.TestCase):
    def test_dual_writes_lose_and_invent_events_and_the_outbox_does_neither(self) -> None:
        self.assertEqual(uploads(), {"documents without an event": 9, "events without a new document": 10})
        self.assertEqual(set(uploads(mode="outbox").values()), {0})

    def test_a_hot_key_sets_the_lag_and_keying_by_chunk_spreads_it(self) -> None:
        hot = lag_minutes(morning(400), 12)
        spread = lag_minutes(split_key(morning(400), "fee-schedule", 40), 12)
        self.assertGreater(hot["slowest partition min"], 3 * hot["even spread min"])
        self.assertLess(spread["slowest partition min"], hot["slowest partition min"] / 2)

    def test_compaction_keeps_one_record_per_live_document(self) -> None:
        h = history()
        self.assertEqual((len(h), len(compacted(h))), (14600, 2641))
        self.assertEqual(compacted([("a", "v1"), ("a", None), ("b", "v1")]), {"b": "v1"})
        self.assertLess(rebuild_minutes(len(compacted(h))), rebuild_minutes(len(h)) / 5)


class TestEmbedder(unittest.TestCase):
    def test_batches_buy_throughput_with_delay_and_a_wait_cap_bounds_it(self) -> None:
        self.assertFalse(embed(1)["keeps up"])
        self.assertEqual((embed(512)["delay ms"], embed(512, max_wait_ms=200)["delay ms"]), (7193, 137))
        self.assertFalse(embed(512, arrivals_per_s=2000)["keeps up"])


if __name__ == "__main__":
    unittest.main()
