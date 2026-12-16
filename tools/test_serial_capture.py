"""Synthetic analyzer checks; these never open a serial port."""
import unittest
import contextlib
import io
import json
import tempfile
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch
from serial_capture import analyze, capture


def fixture():
    events = [dict(host_s=0.1, text="rst:0x1 (POWERON_RESET),boot:0x13"),
              dict(host_s=0.2, text="BLACKWALL | Phase 1 smoke | 0.1.0"),
              dict(host_s=0.3, text="[CORE] chip=ESP32-D0WD-V3 rev=301 cores=2 flash_bytes=4194304 reset=1"),
              dict(host_s=0.4, text="[CORE] READY")]
    events += [dict(host_s=0.4 + i, text=f"[CORE] uptime_ms={i * 1000} free_heap=300000 min_heap=299000")
               for i in range(1, 600)]
    return events


class AnalyzeTests(unittest.TestCase):
    def test_complete_capture_excludes_startup_reset(self):
        self.assertEqual(analyze(fixture(), 0.4, 600.4, 600)["result"], "PASS")

    def test_missing_heartbeat_is_observed_uptime_gap(self):
        events = fixture()
        del events[100]
        result = analyze(events, 0.4, 600.4, 600)
        self.assertEqual(result["observed_uptime_gaps_over_1500ms"][0]["device_ms"], 2000)
        self.assertNotEqual(result["result"], "PASS")

    def test_host_delay_does_not_become_device_gap(self):
        events = fixture()
        events[100]["host_s"] += 0.7
        result = analyze(events, 0.4, 600.4, 600)
        self.assertEqual(result["observed_uptime_gaps_over_1500ms"], [])
        self.assertEqual(len(result["host_delivery_delays_over_1500ms"]), 1)

    def test_reboot_and_uptime_regression_fail(self):
        events = fixture()
        events[100]["text"] = "[CORE] uptime_ms=1000 free_heap=300000 min_heap=299000"
        events.append(dict(host_s=200, text="rst:0xc"))
        result = analyze(events, 0.4, 600.4, 600)
        self.assertFalse(result["gates"]["device_uptime_monotonic"])
        self.assertFalse(result["gates"]["no_runtime_reset_or_fault"])

    def test_corruption_fails_even_without_missing_heartbeat(self):
        events = fixture()
        events.insert(100, dict(host_s=96.5, text="\ufffd" * 64))
        result = analyze(events, 0.4, 600.4, 600)
        self.assertEqual(len(result["corrupted_serial_lines"]), 1)
        self.assertEqual(result["observed_uptime_gaps_over_1500ms"], [])
        self.assertNotEqual(result["result"], "PASS")

    def test_reset_sharing_ready_timestamp_is_not_excluded(self):
        events = fixture()
        events.insert(4, dict(host_s=0.4, text="rst:0xc"))
        self.assertFalse(analyze(events, 0.4, 600.4, 600)["gates"]["no_runtime_reset_or_fault"])

    def test_declining_heap_requires_review(self):
        events = fixture()
        events[-1]["text"] = "[CORE] uptime_ms=599000 free_heap=299999 min_heap=298999"
        self.assertFalse(analyze(events, 0.4, 600.4, 600)["gates"]["heap_stable"])

    def test_short_capture_never_passes_phase1(self):
        self.assertFalse(analyze(fixture(), 0.4, 599.4, 599)["gates"]["ten_minutes"])

    def test_no_ready_never_passes(self):
        self.assertNotEqual(analyze(fixture(), None, 60, 600)["result"], "PASS")

    def test_missing_tail_or_banner_never_passes(self):
        self.assertFalse(analyze(fixture()[:-5], 0.4, 600.4, 600)["gates"]["heartbeat_coverage"])
        events = fixture()
        del events[1]
        self.assertFalse(analyze(events, 0.4, 600.4, 600)["gates"]["startup_banner"])


class CaptureTests(unittest.TestCase):
    def run_fake_capture(self, fail_read=False):
        clock = SimpleNamespace(now=0.0)

        class FakePort:
            is_open = False
            in_waiting = 0

            def open(self):
                self.is_open = True

            def close(self):
                self.is_open = False

            def read(self, size):
                if fail_read:
                    raise OSError("synthetic disconnect")
                self.assert_timeout()
                clock.now += self.timeout
                return b""  # A silent device must still reach the startup deadline.

            def assert_timeout(self):
                assert 0 < self.timeout <= 0.2

        fake = FakePort()
        scratch = Path(__file__).resolve().parents[1] / ".cache" / "temp"
        scratch.mkdir(parents=True, exist_ok=True)
        with tempfile.TemporaryDirectory(dir=scratch) as temporary:
            destination = Path(temporary) / "capture"
            args = SimpleNamespace(port="COM9", seconds=600, output=str(destination), reset_on_open=False)
            identity = SimpleNamespace(device="COM9", vid=0x10C4, pid=0xEA60)
            with patch("serial.Serial", return_value=fake), \
                    patch("serial.tools.list_ports.comports", return_value=[identity]), \
                    patch("serial_capture.time.perf_counter", side_effect=lambda: clock.now), \
                    contextlib.redirect_stdout(io.StringIO()):
                result = capture(args)
            summary = json.loads((destination / "summary.json").read_text())
        self.assertEqual(result, 1)
        self.assertFalse(fake.is_open)
        self.assertTrue(summary["port_closed"])
        return clock.now, summary

    def test_silent_device_uses_elapsed_deadline_and_closes(self):
        duration, summary = self.run_fake_capture()
        self.assertGreaterEqual(duration, 60)
        self.assertLess(duration, 60.3)
        self.assertIn("No READY", summary["error"])

    def test_disconnect_saves_error_and_closes(self):
        _, summary = self.run_fake_capture(fail_read=True)
        self.assertIn("synthetic disconnect", summary["error"])


if __name__ == "__main__":
    unittest.main()
