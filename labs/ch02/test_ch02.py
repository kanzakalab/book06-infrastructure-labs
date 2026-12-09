from __future__ import annotations

import hashlib
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from ch02.images import (FINAL, FINAL_SPEC, FIRST, FIRST_SPEC, admit, cut_share, digest, fetch_ok,  # noqa: E402
                         findings, lint, rebuild_mb, sign, size_gb)
from ch02.supply import exposure_days, pull_minutes, rollout_pull, worst  # noqa: E402
from ch02.reproducible import SOURCE, build  # noqa: E402


class TestImages(unittest.TestCase):
    def test_the_multi_stage_image_is_far_smaller(self) -> None:
        self.assertEqual((size_gb(FIRST), size_gb(FINAL)), (18.99, 1.19))
        self.assertGreater(cut_share(FIRST, FINAL), 0.7)

    def test_layer_order_decides_what_a_code_change_rebuilds(self) -> None:
        self.assertEqual((rebuild_mb(FIRST, "application code"), rebuild_mb(FINAL, "application code")), (12340, 40))

    def test_the_first_image_fails_four_rules_and_the_final_none(self) -> None:
        self.assertEqual(len(lint(FIRST_SPEC)), 4)
        self.assertEqual(lint(FINAL_SPEC), [])

    def test_advisories_are_found_in_the_bill_of_materials(self) -> None:
        self.assertEqual(len(findings(FIRST)), 3)
        self.assertEqual(findings(FINAL), [])


class TestTrust(unittest.TestCase):
    def test_only_the_signed_digest_is_admitted(self) -> None:
        sig = sign(digest(FINAL))
        self.assertEqual((admit(FINAL, sig), admit(FIRST, sig)), ("admitted", "refused: unsigned digest"))

    def test_a_truncated_download_fails_its_checksum(self) -> None:
        data = b"w" * 4096
        good = hashlib.sha256(data).hexdigest()
        self.assertEqual((fetch_ok(data, good), fetch_ok(data[:-1], good)), (True, False))


class TestSupply(unittest.TestCase):
    def test_a_patch_waits_for_the_slowest_release_cadence(self) -> None:
        self.assertEqual(worst(exposure_days(3, 7, False)), ("release-gate", 57.01))

    def test_a_rebuild_bot_bounds_exposure_by_the_base_schedule(self) -> None:
        d = exposure_days(3, 7, True)
        self.assertLess(max(d.values()), 4.1)
        self.assertLess(max(exposure_days(3, 0, True).values()), 0.05)

    def test_the_registry_link_sets_the_pull_time_and_waves_do_not_shorten_it(self) -> None:
        self.assertEqual((pull_minutes(10, 1, 10), pull_minutes(10, 10, 10)), (1.59, 0.16))
        self.assertEqual(pull_minutes(10, 1, 10, ("gpu runtime base",)), 0.65)
        self.assertGreaterEqual(rollout_pull(10, 1, 10, max_parallel=2), pull_minutes(10, 1, 10))


class TestReproducible(unittest.TestCase):
    def test_only_a_normalised_build_gives_the_same_digest_twice(self) -> None:
        self.assertNotEqual(build(SOURCE, 1000, False), build(SOURCE, 2000, False))
        self.assertEqual(build(SOURCE, 1000, True), build(SOURCE, 2000, True))


if __name__ == "__main__":
    unittest.main()
