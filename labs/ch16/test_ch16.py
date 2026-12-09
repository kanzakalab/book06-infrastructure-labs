from __future__ import annotations

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from ch16.sovereign import LEVELS, import_check, landed, manifest, room, spares  # noqa: E402
from ch16.gap import completes, days_until_skew, latest_start, months_of_headroom  # noqa: E402
from ch16.bundle import bundle_mb, carry_minutes  # noqa: E402

FILES = {"model-server.img": b"image", "engine.img": b"engine", "weights.manifest": b"manifest"}
NEEDS = {"model-server.img": ["engine.img", "gpu-runtime-base.img"]}


class TestTheGap(unittest.TestCase):
    def test_a_clean_bundle_is_accepted(self) -> None:
        self.assertEqual(import_check(FILES, manifest(FILES), NEEDS, {"gpu-runtime-base.img"}), [])

    def test_alteration_and_extras_are_refused(self) -> None:
        bad = {**FILES, "engine.img": b"engine!", "notes.txt": b"x"}
        self.assertEqual(import_check(bad, manifest(FILES), NEEDS, {"gpu-runtime-base.img"}),
                         ["altered engine.img", "unlisted notes.txt"])

    def test_a_forgotten_dependency_is_found_at_the_gap(self) -> None:
        self.assertEqual(import_check(FILES, manifest(FILES), NEEDS, set()), ["model-server.img needs gpu-runtime-base.img"])


class TestTheRoom(unittest.TestCase):
    def test_shedding_load_more_than_doubles_the_time_to_throttle(self) -> None:
        self.assertEqual([room(120, kw) for kw in LEVELS.values()], [33, 47, 72])

    def test_spares_follow_lead_time(self) -> None:
        self.assertEqual([spares(4, 0.05, w) for w in (1, 6, 12)], [0, 1, 1])
        self.assertEqual(spares(8, 0.08, 12), 1)

    def test_duty_and_freight_raise_the_landed_cost(self) -> None:
        self.assertEqual(landed(900_000, 0.37, 60_000), 1_315_200)


class TestGap(unittest.TestCase):
    def test_an_orderly_shutdown_must_start_while_battery_remains(self) -> None:
        self.assertEqual((latest_start(), latest_start(1.0)), (33, 13))
        self.assertFalse(completes(35))

    def test_clocks_without_a_source_drift_apart_within_hours(self) -> None:
        self.assertEqual((days_until_skew(1), days_until_skew(300)), (0.3, 99.2))

    def test_better_cooling_buys_room_for_another_server(self) -> None:
        self.assertEqual((months_of_headroom()["servers that fit"], months_of_headroom(pue=1.4)["servers that fit"]), (1, 2))


class TestBundle(unittest.TestCase):
    def test_a_code_release_is_tiny_but_the_crossing_costs_the_same_ceremony(self) -> None:
        code = bundle_mb(in_cage={"gpu runtime base", "python dependencies", "engine image", "model weights"})
        self.assertEqual((bundle_mb(), code), (10498, 48))
        self.assertEqual((carry_minutes(bundle_mb()), carry_minutes(code)), (46.4, 45.0))


if __name__ == "__main__":
    unittest.main()
