"""Synthetic tests for the local, read-only NEXUS snapshot view."""

import base64
import csv
import io
import json
import sys
import tempfile
import threading
import unittest
import urllib.error
import urllib.request
from http.server import ThreadingHTTPServer
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
import nexus  # noqa: E402


RAW_SSID = "<script>alert(1)</script> Lab"
RAW_BSSID = "02:10:20:30:40:50"


def event_line(reason="known_ap_seen", seen=2, uptime=4600):
    return (f"[SENTINEL] event reason={reason} baseline_version=1 "
            f"baseline_ssid={RAW_SSID} baseline_bssid={RAW_BSSID} "
            "baseline_channel=2 scan_channel=2 windows=3/3 "
            f"adequate_windows=3 seen={seen} scan_errors=0 coverage_ms=360 "
            f"session_started_ms=400 event_uptime_ms={uptime}")


class NexusParsingTests(unittest.TestCase):
    def test_parses_bounded_event_and_discards_identity(self):
        event = nexus.parse_event(event_line())
        self.assertEqual(event["reason"], "known_ap_seen")
        self.assertEqual(event["coverage_ms"], 360)
        self.assertEqual(event["event_uptime_ms"], 4600)
        self.assertNotIn(RAW_SSID, json.dumps(event))
        self.assertNotIn(RAW_BSSID, json.dumps(event))
        for bad in (event_line(reason="<script>"),
                    event_line().replace("windows=3/3", "windows=9/3"),
                    event_line().replace("coverage_ms=360", "coverage_ms=999")):
            with self.assertRaises(ValueError):
                nexus.parse_event(bad)

    def test_imports_only_complete_ring_snapshot_in_order(self):
        nexus.PRIVATE_ROOT.mkdir(parents=True, exist_ok=True)
        with tempfile.TemporaryDirectory(dir=nexus.PRIVATE_ROOT) as temporary:
            folder = Path(temporary)
            (folder / "capture_summary.json").write_text(
                json.dumps({"phase": "complete", "error": None,
                            "started_utc": "2026-12-16T00:00:00+00:00"}), encoding="utf-8")
            lines = [event_line(), "[SENTINEL] stored_events=2/4",
                     event_line(uptime=4600),
                     event_line(reason="known_ap_not_seen", seen=0, uptime=9000),
                     "[SENTINEL] cooldown_armed=1 reason=known_ap_not_seen "
                     "suppressed=2 last_suppressed_uptime_ms=9200 "
                     "cooldown_ms=300000 epoch=boot"]
            (folder / "serial.jsonl").write_text(
                "".join(json.dumps({"host_s": i, "text": line}) + "\n"
                        for i, line in enumerate(lines)), encoding="utf-8")
            snapshot = nexus.load_snapshot(folder)
            self.assertEqual([e["reason"] for e in snapshot["events"]],
                             ["known_ap_seen", "known_ap_not_seen"])
            self.assertEqual([e["index"] for e in snapshot["events"]], [1, 2])
            self.assertNotIn(RAW_SSID, json.dumps(snapshot))
            self.assertNotIn(RAW_BSSID, json.dumps(snapshot))
            with (folder / "serial.jsonl").open("a", encoding="utf-8") as output:
                output.write(json.dumps({"host_s": 5, "text": "[SENTINEL] stored_events=1/4"}) + "\n")
            with self.assertRaisesRegex(ValueError, "No complete"):
                nexus.load_snapshot(folder)

    def test_redacted_exports_and_escaped_html(self):
        event = nexus.parse_event(event_line())
        event["index"] = 1
        snapshot = {"schema_version": 1, "source": "captured_events_ring",
                    "capture_started_utc": "<script>bad</script>", "events": [event]}
        rendered = nexus.html_view(snapshot, "<img src=x onerror=bad>").decode()
        self.assertIn("&lt;script&gt;bad&lt;/script&gt;", rendered)
        self.assertIn("&lt;img src=x onerror=bad&gt;", rendered)
        self.assertNotIn("<script>", rendered)
        self.assertNotIn(RAW_SSID, rendered)
        self.assertNotIn(RAW_BSSID, rendered)
        tainted = {**snapshot, "events": [{**event, "reason": "<b>injected</b>"}]}
        self.assertIn("&lt;b&gt;injected&lt;/b&gt;", nexus.html_view(tainted, "safe").decode())
        encoded_json = nexus.json_export(snapshot).decode()
        encoded_csv = nexus.csv_export(snapshot).decode()
        self.assertNotIn(RAW_SSID, encoded_json + encoded_csv)
        self.assertNotIn(RAW_BSSID, encoded_json + encoded_csv)
        self.assertEqual(json.loads(encoded_json)["events"][0]["reason"], "known_ap_seen")
        rows = list(csv.DictReader(io.StringIO(encoded_csv)))
        self.assertEqual(rows[0]["reason"], "known_ap_seen")
        self.assertEqual(rows[0]["coverage_ms"], "360")
        self.assertEqual(tuple(rows[0]), nexus.EVENT_COLUMNS)


class NexusRouteTests(unittest.TestCase):
    def test_all_routes_require_authentication_and_server_is_read_only(self):
        event = nexus.parse_event(event_line())
        event["index"] = 1
        snapshot = {"schema_version": 1, "source": "captured_events_ring",
                    "capture_started_utc": "2026-12-16T00:00:00+00:00", "events": [event]}
        (nexus.PROJECT_ROOT / ".cache").mkdir(exist_ok=True)
        temporary = tempfile.TemporaryDirectory(dir=nexus.PROJECT_ROOT / ".cache")
        token_path = Path(temporary.name) / "token"
        token = nexus.load_or_create_token(token_path)
        self.assertEqual(token, nexus.load_or_create_token(token_path))
        self.assertGreaterEqual(len(token), 32)
        server = ThreadingHTTPServer(("127.0.0.1", 0),
                                     nexus.make_handler(snapshot, token, "test capture"))
        worker = threading.Thread(target=server.serve_forever, daemon=True)
        worker.start()
        base = f"http://127.0.0.1:{server.server_port}"
        authorized = "Basic " + base64.b64encode(("nexus:" + token).encode()).decode()

        def request(path, auth=None, method="GET", host=None):
            headers = {}
            if auth:
                headers["Authorization"] = auth
            if host:
                headers["Host"] = host
            return urllib.request.Request(base + path, headers=headers, method=method)

        try:
            self.assertEqual(server.server_address[0], "127.0.0.1")
            for route in ("/", "/events.json", "/events.csv", "/missing"):
                with self.assertRaises(urllib.error.HTTPError) as error:
                    urllib.request.urlopen(request(route), timeout=2)
                self.assertEqual(error.exception.code, 401)
            for method in ("HEAD", "POST"):
                with self.assertRaises(urllib.error.HTTPError) as error:
                    urllib.request.urlopen(request("/events.json", method=method), timeout=2)
                self.assertEqual(error.exception.code, 401)
            with self.assertRaises(urllib.error.HTTPError) as error:
                urllib.request.urlopen(request("/events.json", "Basic bad"), timeout=2)
            self.assertEqual(error.exception.code, 401)
            for route in ("/", "/events.json", "/events.csv"):
                with urllib.request.urlopen(request(route, authorized), timeout=2) as response:
                    self.assertEqual(response.status, 200)
                    self.assertEqual(response.headers["Cache-Control"], "no-store")
                    self.assertNotIn(RAW_SSID, response.read().decode())
            for route, method, expected in (("/missing", "GET", 404),
                                            ("/events.json", "POST", 405)):
                with self.assertRaises(urllib.error.HTTPError) as error:
                    urllib.request.urlopen(request(route, authorized, method), timeout=2)
                self.assertEqual(error.exception.code, expected)
            with self.assertRaises(urllib.error.HTTPError) as error:
                urllib.request.urlopen(request("/", authorized, host="evil.example"), timeout=2)
            self.assertEqual(error.exception.code, 400)
        finally:
            server.shutdown()
            server.server_close()
            worker.join(timeout=2)
            temporary.cleanup()


if __name__ == "__main__":
    unittest.main()
