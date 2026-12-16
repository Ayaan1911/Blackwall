"""Synthetic incremental-capture tests; no serial port or device is used."""

import base64
import json
import os
import sys
import tempfile
import threading
import unittest
import urllib.error
import urllib.request
from http.server import ThreadingHTTPServer
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
import nexus  # noqa: E402

RAW_SSID = "<script>synthetic</script>"
RAW_BSSID = "02:10:20:30:40:50"


def event_line(reason="known_ap_seen", uptime=1000):
    return (f"[SENTINEL] event reason={reason} baseline_version=1 "
            f"baseline_ssid={RAW_SSID} baseline_bssid={RAW_BSSID} "
            "baseline_channel=6 scan_channel=6 windows=3/3 "
            "adequate_windows=3 seen=1 scan_errors=0 coverage_ms=360 "
            f"session_started_ms=100 event_uptime_ms={uptime}")


def record(text):
    return (json.dumps({"host_s": 1.0, "text": text}) + "\n").encode()


class FollowTests(unittest.TestCase):
    def setUp(self):
        nexus.PRIVATE_ROOT.mkdir(parents=True, exist_ok=True)
        self.temporary = tempfile.TemporaryDirectory(dir=nexus.PRIVATE_ROOT)
        self.directory = Path(self.temporary.name)
        self.log = self.directory / "serial.jsonl"
        self.follower = nexus.CaptureFollower(self.directory)

    def tearDown(self):
        self.temporary.cleanup()

    def append(self, *texts):
        with self.log.open("ab") as output:
            for text in texts:
                output.write(record(text))

    def test_appended_partial_duplicate_and_malformed_snapshots(self):
        self.assertEqual(self.follower.poll()["capture_state"], "waiting_for_capture")
        self.append("[SENTINEL] stored_events=1/4", event_line())
        first = self.follower.poll()
        self.assertEqual((first["generation"], len(first["events"])), (1, 1))
        self.assertNotIn(RAW_SSID, json.dumps(first))
        self.assertNotIn(RAW_BSSID, json.dumps(first))

        self.append("[SENTINEL] stored_events=2/4", event_line())
        self.assertEqual(self.follower.poll()["generation"], 1)
        unfinished = record(event_line("known_ap_not_seen", 2000))
        with self.log.open("ab") as output:
            output.write(unfinished[:15])
        self.assertEqual(self.follower.poll()["generation"], 1)
        with self.log.open("ab") as output:
            output.write(unfinished[15:])
        second = self.follower.poll()
        self.assertEqual([e["reason"] for e in second["events"]],
                         ["known_ap_seen", "known_ap_not_seen"])
        self.assertEqual(second["generation"], 2)

        self.append("[SENTINEL] stored_events=2/4", event_line(),
                    event_line("known_ap_not_seen", 2000))
        self.assertEqual(self.follower.poll()["generation"], 2)
        self.append("[SENTINEL] stored_events=2/4", event_line())
        with self.log.open("ab") as output:
            output.write(b"{not-json}\n")
        self.append(event_line("known_ap_not_seen", 3000))
        damaged = self.follower.poll()
        self.assertEqual(damaged["generation"], 2)
        self.assertGreaterEqual(damaged["malformed_records"], 1)
        self.append("[SENTINEL] stored_events=5/4", event_line(uptime=3250))
        invalid_marker = self.follower.poll()
        self.assertEqual(invalid_marker["generation"], 2)
        self.assertGreaterEqual(invalid_marker["malformed_records"], 2)
        self.append("[SENTINEL] stored_events=1/4", event_line("bad_reason", 3500))
        rejected = self.follower.poll()
        self.assertEqual(rejected["generation"], 2)
        self.assertGreaterEqual(rejected["malformed_records"], 3)
        self.append("[SENTINEL] stored_events=1/4", event_line(uptime=4000))
        recovered = self.follower.poll()
        self.assertEqual(recovered["events"][0]["event_uptime_ms"], 4000)
        self.assertEqual(recovered["generation"], 3)

    def test_truncation_replacement_completion_and_bounds(self):
        self.append("[SENTINEL] stored_events=1/4", event_line())
        self.assertEqual(self.follower.poll()["generation"], 1)
        self.log.write_bytes(b"")
        self.assertEqual(self.follower.poll()["generation"], 1)
        self.append("[SENTINEL] stored_events=2/4", event_line())
        self.assertEqual(self.follower.poll()["generation"], 1)
        summary = self.directory / "capture_summary.json"
        summary.write_text(json.dumps({"phase": "complete", "error": None,
                                       "started_utc": "2026-12-16T00:00:00+00:00"}),
                           encoding="utf-8")
        partial = self.follower.poll()
        self.assertEqual(partial["capture_state"], "complete_with_partial_snapshot")
        self.assertEqual(partial["generation"], 1)
        self.append(event_line("known_ap_not_seen", 2000))
        self.assertEqual(self.follower.poll()["generation"], 2)
        log_time = self.log.stat().st_mtime_ns
        os.utime(summary, ns=(log_time + 1_000_000, log_time + 1_000_000))
        completed = self.follower.poll()
        self.assertEqual(completed["capture_state"], "complete")
        self.assertEqual(completed["capture_started_utc"], "2026-12-16T00:00:00+00:00")
        self.assertEqual(completed["generation"], 2)
        summary.write_text(json.dumps({"phase": "complete", "error": "synthetic failure",
                                       "started_utc": "2026-12-16T00:00:00+00:00"}),
                           encoding="utf-8")
        self.assertEqual(self.follower.poll()["capture_state"], "capture_error")
        self.assertEqual(self.follower.poll()["generation"], 2)

        replacement = self.directory / "replacement.tmp"
        replacement.write_bytes(record("[SENTINEL] stored_events=1/4"))
        os.replace(replacement, self.log)
        awaiting = self.follower.poll()
        self.assertEqual(awaiting["generation"], 2)
        self.assertEqual(awaiting["capture_started_utc"], "2026-12-16T00:00:00+00:00")
        self.append(event_line("scan_failed", 3000))
        replaced = self.follower.poll()
        self.assertEqual(replaced["generation"], 3)
        self.assertEqual(replaced["events"][0]["reason"], "scan_failed")
        self.assertEqual(replaced["capture_started_utc"], "pending")

        with self.log.open("ab") as output:
            output.write(b"x" * (nexus.MAX_LINE_BYTES + 100) + b"\n")
        bounded = self.follower.poll()
        self.assertLessEqual(len(self.follower.partial), nexus.MAX_LINE_BYTES)
        self.assertEqual(len(bounded["events"]), 1)
        self.assertGreaterEqual(bounded["malformed_records"], 1)
        with mock.patch.object(nexus, "MAX_CAPTURE_BYTES", self.follower.bytes_read + 12):
            self.append("[CORE] heartbeat")
            limited = self.follower.poll()
        self.assertEqual(limited["capture_state"], "limit_exceeded")
        self.assertEqual(limited["generation"], 3)

    def test_routes_require_authentication_after_live_update(self):
        token = "synthetic-token-012345678901234567890123456789"
        server = ThreadingHTTPServer(("127.0.0.1", 0),
                                     nexus.make_handler(self.follower, token, "private capture"))
        worker = threading.Thread(target=server.serve_forever, daemon=True)
        worker.start()
        base = f"http://127.0.0.1:{server.server_port}"
        auth = "Basic " + base64.b64encode(("nexus:" + token).encode()).decode()

        def request(path, authorized=False, method="GET"):
            headers = {"Authorization": auth} if authorized else {}
            return urllib.request.Request(base + path, headers=headers, method=method)

        try:
            self.assertEqual(server.server_address[0], "127.0.0.1")
            self.append("[SENTINEL] stored_events=1/4", event_line())
            for route in ("/", "/events.json", "/events.csv", "/missing"):
                with self.assertRaises(urllib.error.HTTPError) as error:
                    urllib.request.urlopen(request(route), timeout=2)
                self.assertEqual(error.exception.code, 401)
            with urllib.request.urlopen(request("/events.json", True), timeout=2) as response:
                first = json.load(response)
            self.assertEqual(first["generation"], 1)
            self.append("[SENTINEL] stored_events=1/4",
                        event_line("known_ap_not_seen", 2000))
            for route in ("/", "/events.json", "/events.csv"):
                with self.assertRaises(urllib.error.HTTPError) as error:
                    urllib.request.urlopen(request(route), timeout=2)
                self.assertEqual(error.exception.code, 401)
            with urllib.request.urlopen(request("/events.json", True), timeout=2) as response:
                current = json.load(response)
                self.assertEqual(response.headers["Cache-Control"], "no-store")
            self.assertEqual(current["generation"], 2)
            self.assertEqual(current["events"][0]["reason"], "known_ap_not_seen")
            with urllib.request.urlopen(request("/", True), timeout=2) as response:
                page = response.read().decode()
            self.assertIn('http-equiv="refresh"', page)
            self.assertNotIn(RAW_SSID, page)
            self.assertNotIn(RAW_BSSID, page)
            with self.assertRaises(urllib.error.HTTPError) as error:
                urllib.request.urlopen(request("/events.json", True, "POST"), timeout=2)
            self.assertEqual(error.exception.code, 405)
        finally:
            server.shutdown()
            server.server_close()
            worker.join(timeout=2)


if __name__ == "__main__":
    unittest.main()
