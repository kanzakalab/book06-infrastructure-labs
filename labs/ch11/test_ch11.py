from __future__ import annotations

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from ch11.artifacts import chunks, cold_start, collect, download, durability, fan_out  # noqa: E402
from ch11.store import cold_start_s, unrecoverable, upload_seconds  # noqa: E402
from ch11.adapters import store_gb, switch_seconds  # noqa: E402
from ch11.forecast import months_to_full  # noqa: E402


class TestDistribution(unittest.TestCase):
    def test_every_cold_start_is_under_two_minutes_and_caching_wins(self) -> None:
        starts = [cold_start(8, 1, False), cold_start(8, 10, False), cold_start(8, 10, True)]
        self.assertEqual(starts, [98.0, 40.4, 34.0])
        self.assertTrue(all(s < 120 for s in starts))

    def test_a_large_model_over_a_slow_link_is_not(self) -> None:
        self.assertGreater(cold_start(35, 1, False), 120)

    def test_nodes_pulling_together_share_the_store(self) -> None:
        self.assertEqual((fan_out(1, 8, 10, 10), fan_out(4, 8, 10, 10)), (6.4, 25.6))


class TestIntegrity(unittest.TestCase):
    def test_a_failed_download_resumes_from_verified_chunks(self) -> None:
        data = bytes(range(256)) * 64
        parts = chunks(data, 1024)
        manifest, source = [d for _, d in parts], [c for c, _ in parts]
        first = download(manifest, source, {9})
        self.assertEqual((first["complete"], len(first["have"])), (False, 9))
        self.assertTrue(download(manifest, source, set(), first["have"])["complete"])

    def test_erasure_coding_uses_half_the_space_and_survives_more(self) -> None:
        self.assertEqual((durability("three copies"), durability("erasure 8+4")),
                         ({"raw per usable": 3.0, "survives failures": 2}, {"raw per usable": 1.5, "survives failures": 4}))

    def test_retention_keeps_what_a_release_references(self) -> None:
        self.assertEqual(collect(["v1", "v2", "v3", "v4", "v5"], {"v2"}), ["v1", "v3"])


class TestStore(unittest.TestCase):
    def test_scrubbing_repairs_before_the_second_copy_fails(self) -> None:
        self.assertEqual([unrecoverable(scrub_every=s) for s in (None, 12, 1)], [6, 2, 0])

    def test_parallel_parts_fill_the_link_and_tiny_parts_waste_it(self) -> None:
        self.assertEqual([upload_seconds(8000, p, n) for p, n in ((8000, 1), (64, 8), (16, 8))], [44.5, 8.1, 10.4])

    def test_a_reserved_share_keeps_the_cold_start_short(self) -> None:
        self.assertEqual((cold_start_s(), cold_start_s(batch_readers=7), cold_start_s(batch_readers=7, reserved_share=0.6)),
                         (16.0, 128.0, 26.7))


class TestAdapters(unittest.TestCase):
    def test_adapters_store_forty_versions_in_less_than_two_full_copies(self) -> None:
        self.assertEqual((store_gb(40), store_gb(40, adapters=True)), (320.0, 14.24))
        self.assertEqual((switch_seconds(False), switch_seconds(True)), (16.0, 0.3))


class TestForecast(unittest.TestCase):
    def test_retention_triples_the_time_to_full(self) -> None:
        self.assertEqual(months_to_full()["months to full"], 19.8)
        self.assertEqual(months_to_full(reclaimed_tb_month=0.3)["months to full"], 59.3)


if __name__ == "__main__":
    unittest.main()
