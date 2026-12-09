from __future__ import annotations

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from ch07.streaming import CERTS, HOPS, balance, first_byte_ms, fixed_hops, renew_due, survives, tabs_streaming  # noqa: E402
from ch07.admission import admit, opening_burst, wasted_tokens  # noqa: E402
from ch07.compression import first_bytes_s  # noqa: E402


class TestStreams(unittest.TestCase):
    def test_two_hops_cut_a_ten_minute_stream(self) -> None:
        self.assertEqual(survives(HOPS, 600, 45), ["bank's outbound proxy", "ingress"])

    def test_heartbeats_alone_are_not_enough(self) -> None:
        self.assertEqual(survives(HOPS, 600, 45, 15), ["bank's outbound proxy", "ingress"])

    def test_fixed_hops_with_heartbeats_cut_nothing(self) -> None:
        self.assertEqual(survives(fixed_hops(), 600, 45, 15), [])

    def test_buffering_delays_the_first_byte_by_seconds(self) -> None:
        self.assertEqual((first_byte_ms(True), first_byte_ms(False)), (27657, 390.0))


class TestConnections(unittest.TestCase):
    def test_http2_lifts_the_per_host_limit(self) -> None:
        self.assertEqual((tabs_streaming(9, False), tabs_streaming(9, True)), (6, 9))

    def test_per_connection_balancing_leaves_a_server_idle(self) -> None:
        self.assertEqual((balance(2, 3, 30, False), balance(2, 3, 30, True)), ([30, 30, 0], [20, 20, 20]))

    def test_certificates_renew_early_and_alert_late(self) -> None:
        self.assertEqual(renew_due(CERTS, 66), {"ingress": "renew", "model server mTLS": "alert", "internal CA": "ok",
                                                "bank link": "renew"})


class TestAdmission(unittest.TestCase):
    def test_a_rate_limit_refuses_people_and_still_overfills_the_gpus(self) -> None:
        r = admit(opening_burst(), "rate", 6)
        self.assertEqual((r["refused"], r["peak open"]), (123, 66))

    def test_an_open_stream_limit_queues_instead_of_refusing(self) -> None:
        self.assertEqual(admit(opening_burst(), "open", 52), {"refused": 0, "peak open": 52, "longest wait s": 58, "still queued": 0})
        self.assertEqual(admit(opening_burst(), "open", 10**6)["peak open"], 82)

    def test_resume_removes_regeneration(self) -> None:
        self.assertEqual((wasted_tokens()["extra share"], wasted_tokens(resume=True)["extra share"]), (0.019, 0.0))


class TestCompression(unittest.TestCase):
    def test_a_compression_buffer_holds_the_stream_unless_flushed(self) -> None:
        self.assertEqual(first_bytes_s(8192), 10.71)
        self.assertEqual(first_bytes_s(8192, flush_each_event=True), first_bytes_s(None))


if __name__ == "__main__":
    unittest.main()
