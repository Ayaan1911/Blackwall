"""Read-only local view of private SENTINEL EVENTS ring snapshots."""

import argparse
import base64
import csv
import hmac
import html
import io
import json
import os
import re
import secrets
import threading
from datetime import datetime
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlsplit


PROJECT_ROOT = Path(__file__).resolve().parents[1]
PRIVATE_ROOT = (PROJECT_ROOT / ".cache" / "verification").resolve()
TOKEN_FILE = PROJECT_ROOT / ".cache" / "nexus" / "token"
MAX_CAPTURE_BYTES = 2_000_000
MAX_CAPTURE_LINES = 20_000
MAX_LINE_BYTES = 8192
READ_CHUNK_BYTES = 8192
CAPACITY = 4
REASONS = frozenset({"known_ap_seen", "known_ap_not_seen", "scan_failed",
                     "coverage_insufficient", "session_incomplete"})
SNAPSHOT = re.compile(r"^\[SENTINEL\] stored_events=([0-4])/4$")
EVENT = re.compile(
    r"^\[SENTINEL\] event reason=(?P<reason>[a-z_]+) "
    r"baseline_version=(?P<baseline_version>\d+) baseline_ssid=(?P<ssid>.*) "
    r"baseline_bssid=(?P<bssid>(?:[0-9a-fA-F]{2}:){5}[0-9a-fA-F]{2}) "
    r"baseline_channel=(?P<baseline_channel>\d+) scan_channel=(?P<scan_channel>\d+) "
    r"windows=(?P<windows>\d+)/(?P<window_limit>\d+) "
    r"adequate_windows=(?P<adequate_windows>\d+) seen=(?P<seen>\d+) "
    r"scan_errors=(?P<scan_errors>\d+) coverage_ms=(?P<coverage_ms>\d+) "
    r"session_started_ms=(?P<session_started_ms>\d+) event_uptime_ms=(?P<event_uptime_ms>\d+)$"
)
EVENT_COLUMNS = ("index", "reason", "target", "baseline_version", "baseline_channel",
                 "scan_channel", "windows", "window_limit", "adequate_windows",
                 "seen", "scan_errors", "coverage_ms", "session_started_ms",
                 "event_uptime_ms")


def parse_event(line):
    match = EVENT.fullmatch(line)
    if not match or match["reason"] not in REASONS:
        raise ValueError("Malformed or unsupported SENTINEL event")
    # The raw identity is validated above and deliberately never enters the
    # returned object, HTML, JSON, or CSV.
    event = {key: int(match[key]) for key in EVENT_COLUMNS
             if key not in ("index", "reason", "target")}
    event.update(reason=match["reason"], target="scoped_ap")
    if (event["baseline_version"] != 1 or not 1 <= event["baseline_channel"] <= 13
            or not 1 <= event["scan_channel"] <= 13
            or event["window_limit"] != 3 or event["windows"] > 3
            or event["adequate_windows"] > event["windows"]
            or event["seen"] > event["windows"] or event["coverage_ms"] > 360
            or event["session_started_ms"] > 0xFFFFFFFF
            or event["event_uptime_ms"] > 0xFFFFFFFF):
        raise ValueError("SENTINEL event outside firmware bounds")
    return event


def load_snapshot(capture_dir):
    directory = Path(capture_dir).resolve()
    if not directory.is_relative_to(PRIVATE_ROOT):
        raise ValueError("Capture must be inside the project's ignored .cache/verification")
    log = directory / "serial.jsonl"
    summary = directory / "capture_summary.json"
    if (not log.resolve().is_relative_to(PRIVATE_ROOT) or
            not summary.resolve().is_relative_to(PRIVATE_ROOT)):
        raise ValueError("Capture files must remain inside the private directory")
    if log.stat().st_size > MAX_CAPTURE_BYTES:
        raise ValueError("Capture exceeds 2 MB import limit")
    metadata = json.loads(summary.read_text(encoding="utf-8"))
    if metadata.get("phase") != "complete" or metadata.get("error") is not None:
        raise ValueError("Capture did not complete")
    latest = None
    pending = None
    line_count = 0
    with log.open("r", encoding="utf-8") as source:
        for raw in source:
            line_count += 1
            if line_count > MAX_CAPTURE_LINES or len(raw) > 8192:
                raise ValueError("Capture exceeds line bounds")
            record = json.loads(raw)
            text = record.get("text")
            if not isinstance(text, str):
                raise ValueError("Capture record lacks text")
            marker = SNAPSHOT.fullmatch(text)
            if marker:
                if pending is not None:
                    raise ValueError("Incomplete preceding EVENTS snapshot")
                count = int(marker[1])
                pending = (count, [])
                if count == 0:
                    latest, pending = [], None
                continue
            if pending is not None and text.startswith("[SENTINEL] event "):
                count, events = pending
                events.append(parse_event(text))
                if len(events) == count:
                    latest, pending = events, None
    if pending is not None or latest is None:
        raise ValueError("No complete EVENTS ring snapshot in capture")
    if len(latest) > CAPACITY:
        raise ValueError("EVENTS snapshot exceeds ring capacity")
    for index, event in enumerate(latest, 1):
        event["index"] = index
    started_utc = metadata.get("started_utc")
    if not isinstance(started_utc, str) or len(started_utc) > 64:
        raise ValueError("Capture start time missing")
    try:
        started = datetime.fromisoformat(started_utc)
    except ValueError as exc:
        raise ValueError("Capture start time invalid") from exc
    if started.tzinfo is None:
        raise ValueError("Capture start time lacks timezone")
    return {"schema_version": 1, "source": "captured_events_ring",
            "capture_started_utc": started.isoformat(), "events": latest}


class CaptureFollower:
    """Incrementally accept complete EVENTS snapshots from one private JSONL file.

    Only redacted ring entries are retained. Partial lines and snapshots are
    bounded; a damaged record invalidates the pending snapshot, not the view.
    """

    def __init__(self, capture_dir):
        self.directory = Path(capture_dir).resolve()
        if not self.directory.is_relative_to(PRIVATE_ROOT):
            raise ValueError("Capture must be inside the project's ignored .cache/verification")
        self.log = self.directory / "serial.jsonl"
        self.summary = self.directory / "capture_summary.json"
        self.lock = threading.Lock()
        self.events = []
        self.has_snapshot = False
        self.generation = 0
        self.malformed = 0
        self.started_utc = "pending"
        self.state = "waiting_for_events"
        self._reset_file()

    def _reset_file(self):
        self.identity = None
        self.offset = 0
        self.mtime_ns = None
        self.tail = b""
        self.partial = b""
        self.discarding = False
        self.pending = None
        self.bytes_read = 0
        self.lines_read = 0
        self.limit_reached = False
        self.malformed = 0
        self.awaiting_new_snapshot = True

    def _bad_record(self):
        self.malformed = min(self.malformed + 1, MAX_CAPTURE_LINES)
        self.pending = None

    def _accept_snapshot(self, events):
        indexed = [{**event, "index": i} for i, event in enumerate(events, 1)]
        if self.awaiting_new_snapshot:
            self.started_utc = "pending"
            self.awaiting_new_snapshot = False
        if not self.has_snapshot or indexed != self.events:
            self.events = indexed
            self.generation += 1
            self.has_snapshot = True

    def _record(self, raw):
        self.lines_read += 1
        if self.lines_read > MAX_CAPTURE_LINES:
            self.limit_reached = True
            return
        try:
            record = json.loads(raw.decode("utf-8"))
            text = record["text"]
            if not isinstance(text, str):
                raise ValueError("Missing text")
        except (UnicodeError, ValueError, KeyError, TypeError):
            self._bad_record()
            return
        marker = SNAPSHOT.fullmatch(text)
        if text.startswith("[SENTINEL] stored_events=") and marker is None:
            self._bad_record()
            return
        if marker:
            if self.pending is not None:
                self._bad_record()
            count = int(marker[1])
            if count == 0:
                self.pending = None
                self._accept_snapshot([])
            else:
                self.pending = (count, [])
            return
        if self.pending is not None and text.startswith("[SENTINEL] event "):
            count, events = self.pending
            try:
                events.append(parse_event(text))
            except ValueError:
                self._bad_record()
                return
            if len(events) == count:
                self._accept_snapshot(events)
                self.pending = None

    def _chunk(self, data):
        pieces = data.split(b"\n")
        for index, piece in enumerate(pieces):
            complete = index < len(pieces) - 1
            if self.discarding:
                if complete:
                    self.discarding = False
                continue
            if len(self.partial) + len(piece) > MAX_LINE_BYTES:
                self.partial = b""
                self._bad_record()
                self.discarding = not complete
                continue
            self.partial += piece
            if complete:
                self._record(self.partial.rstrip(b"\r"))
                self.partial = b""
            if self.limit_reached:
                return

    def _completion(self, log_mtime_ns):
        try:
            if not self.summary.resolve().is_relative_to(PRIVATE_ROOT):
                return "summary_invalid"
            stat = self.summary.stat()
            if stat.st_size > 16384 or stat.st_mtime_ns < log_mtime_ns:
                return "following"
            metadata = json.loads(self.summary.read_text(encoding="utf-8"))
            started = metadata.get("started_utc")
            if isinstance(started, str) and len(started) <= 64:
                parsed = datetime.fromisoformat(started)
                if parsed.tzinfo is not None and not self.awaiting_new_snapshot:
                    self.started_utc = parsed.isoformat()
            if metadata.get("error") is not None or metadata.get("phase") != "complete":
                return "capture_error"
            if self.pending or self.partial:
                return "complete_with_partial_snapshot"
            return "complete_without_snapshot" if self.awaiting_new_snapshot else "complete"
        except FileNotFoundError:
            return "following"
        except (ValueError, TypeError, OSError):
            return "summary_invalid"

    def poll(self):
        with self.lock:
            try:
                if not self.log.resolve().is_relative_to(PRIVATE_ROOT):
                    raise ValueError("Capture path escaped private directory")
                stat = self.log.stat()
            except FileNotFoundError:
                self._reset_file()
                self.state = "waiting_for_capture"
                return self._snapshot()
            identity = (stat.st_dev, stat.st_ino)
            replaced = (self.identity is not None and identity != self.identity)
            rewritten = (self.identity is not None and stat.st_size == self.offset
                         and stat.st_mtime_ns != self.mtime_ns)
            if replaced or stat.st_size < self.offset or rewritten:
                self._reset_file()
            self.identity = identity
            self.mtime_ns = stat.st_mtime_ns
            if self.limit_reached:
                self.state = "limit_exceeded"
                return self._snapshot()
            try:
                source_file = self.log.open("rb")
            except (FileNotFoundError, PermissionError):
                self._reset_file()
                self.state = "waiting_for_capture"
                return self._snapshot()
            with source_file as source:
                if self.tail and self.offset >= len(self.tail):
                    source.seek(self.offset - len(self.tail))
                    if source.read(len(self.tail)) != self.tail:
                        self._reset_file()
                        self.identity = identity
                end = stat.st_size
                source.seek(self.offset)
                while self.offset < end and not self.limit_reached:
                    remaining = MAX_CAPTURE_BYTES - self.bytes_read
                    if remaining <= 0:
                        self.limit_reached = True
                        break
                    chunk = source.read(min(READ_CHUNK_BYTES, end - self.offset, remaining))
                    if not chunk:
                        break
                    self._chunk(chunk)
                    self.offset += len(chunk)
                    self.bytes_read += len(chunk)
                    self.tail = (self.tail + chunk)[-128:]
                if self.offset < end and self.bytes_read >= MAX_CAPTURE_BYTES:
                    self.limit_reached = True
            if self.limit_reached:
                self.state = "limit_exceeded"
            else:
                completion = self._completion(stat.st_mtime_ns)
                self.state = ("following_with_malformed_records" if self.malformed and
                              completion == "following" else
                              "complete_with_malformed_records" if self.malformed and
                              completion == "complete" else completion)
            return self._snapshot()

    def _snapshot(self):
        return {"schema_version": 1, "source": "followed_events_ring",
                "capture_started_utc": self.started_utc, "capture_state": self.state,
                "generation": self.generation, "malformed_records": self.malformed,
                "events": [event.copy() for event in self.events]}


def json_export(snapshot):
    return (json.dumps(snapshot, ensure_ascii=True, indent=2) + "\n").encode("utf-8")


def csv_export(snapshot):
    output = io.StringIO(newline="")
    writer = csv.DictWriter(output, fieldnames=EVENT_COLUMNS, lineterminator="\r\n")
    writer.writeheader()
    writer.writerows(snapshot["events"])
    return output.getvalue().encode("utf-8")


def html_view(snapshot, label, follow=False):
    esc = lambda value: html.escape(str(value), quote=True)
    headers = ("#", "Reason", "Target", "Baseline v", "Baseline ch", "Scan ch",
               "Windows", "Adequate", "Seen", "Errors", "Coverage ms", "Uptime ms")
    rows = []
    for event in snapshot["events"]:
        cells = (event["index"], event["reason"], event["target"],
                 event["baseline_version"], event["baseline_channel"],
                 event["scan_channel"], f'{event["windows"]}/{event["window_limit"]}',
                 event["adequate_windows"], event["seen"], event["scan_errors"],
                 event["coverage_ms"], event["event_uptime_ms"])
        rows.append("<tr>" + "".join(f"<td>{esc(cell)}</td>" for cell in cells) + "</tr>")
    if not rows:
        rows.append('<tr><td colspan="12">No stored events</td></tr>')
    refresh = '<meta http-equiv="refresh" content="2">' if follow else ""
    state = snapshot.get("capture_state", "complete")
    page = ("<!doctype html><html lang=\"en\"><meta charset=\"utf-8\">" + refresh +
            "<meta name=\"viewport\" content=\"width=device-width,initial-scale=1\">"
            "<title>BLACKWALL NEXUS</title><h1>BLACKWALL NEXUS</h1>"
            f"<p>Imported ring snapshot: {esc(label)}. Capture started: "
            f"{esc(snapshot['capture_started_utc'])}. State: {esc(state)}. "
            "Device uptime orders the timeline.</p>"
            "<p>Identifiers are redacted. Not seen means no target observation during "
            "the recorded scan coverage; it does not prove continuous absence.</p>"
            '<nav><a href="/events.json">Redacted JSON</a> · '
            '<a href="/events.csv">Redacted CSV</a></nav>'
            "<table><thead><tr>" + "".join(f"<th>{esc(h)}</th>" for h in headers)
            + "</tr></thead><tbody>" + "".join(rows) + "</tbody></table></html>")
    return page.encode("utf-8")


def make_handler(snapshot, token, label):
    follow = isinstance(snapshot, CaptureFollower)
    route_types = {"/": "text/html; charset=utf-8",
                   "/events.json": "application/json; charset=utf-8",
                   "/events.csv": "text/csv; charset=utf-8"}

    class Handler(BaseHTTPRequestHandler):
        def log_message(self, *_args):
            pass  # Do not log requested paths or credentials.

        def _authorized(self):
            header = self.headers.get("Authorization", "")
            if len(header) > 256 or not header.startswith("Basic "):
                return False
            try:
                decoded = base64.b64decode(header[6:], validate=True).decode("utf-8")
            except (ValueError, UnicodeError):
                return False
            return hmac.compare_digest(decoded, "nexus:" + token)

        def _respond(self, status, content_type, body, send_body):
            self.send_response(status)
            self.send_header("Content-Type", content_type)
            self.send_header("Content-Length", str(len(body)))
            self.send_header("Cache-Control", "no-store")
            self.send_header("X-Content-Type-Options", "nosniff")
            self.send_header("X-Frame-Options", "DENY")
            self.send_header("Referrer-Policy", "no-referrer")
            self.send_header("Content-Security-Policy", "default-src 'none'; base-uri 'none'; form-action 'none'")
            if status == 401:
                self.send_header("WWW-Authenticate", 'Basic realm="BLACKWALL NEXUS"')
            self.end_headers()
            if send_body:
                self.wfile.write(body)

        def _serve(self, send_body=True, allowed_method=True):
            expected_hosts = {f"127.0.0.1:{self.server.server_port}",
                              f"localhost:{self.server.server_port}"}
            if not self._authorized():
                self._respond(401, "text/plain; charset=utf-8", b"Authentication required\n", send_body)
                return
            if self.headers.get("Host") not in expected_hosts:
                self._respond(400, "text/plain; charset=utf-8", b"Invalid host\n", send_body)
                return
            if not allowed_method:
                self._respond(405, "text/plain; charset=utf-8", b"Read only\n", send_body)
                return
            route = urlsplit(self.path).path
            if route not in route_types:
                self._respond(404, "text/plain; charset=utf-8", b"Not found\n", send_body)
                return
            current = snapshot.poll() if follow else snapshot
            body = (html_view(current, label, follow=follow) if route == "/" else
                    json_export(current) if route == "/events.json" else csv_export(current))
            self._respond(200, route_types[route], body, send_body)

        def do_GET(self):
            self._serve()

        def do_HEAD(self):
            self._serve(send_body=False)

        def do_POST(self):
            self._serve(allowed_method=False)

        do_PUT = do_DELETE = do_PATCH = do_OPTIONS = do_TRACE = do_POST

    return Handler


def load_or_create_token(path):
    path = Path(path).resolve()
    if not path.is_relative_to((PROJECT_ROOT / ".cache").resolve()):
        raise ValueError("Access token must stay inside ignored project .cache")
    path.parent.mkdir(parents=True, exist_ok=True)
    try:
        with path.open("r", encoding="ascii") as source:
            token = source.read().strip()
    except FileNotFoundError:
        token = secrets.token_urlsafe(32)
        try:
            descriptor = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
        except FileExistsError:
            return load_or_create_token(path)
        with os.fdopen(descriptor, "w", encoding="ascii") as target:
            target.write(token + "\n")
    if len(token) < 32:
        raise ValueError("Access token is too short")
    return token


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--capture-dir", required=True)
    parser.add_argument("--port", type=int, default=8765)
    parser.add_argument("--check", action="store_true",
                        help="Validate a private ring snapshot and print only redacted counts")
    parser.add_argument("--follow", action="store_true",
                        help="Follow a private JSONL capture as it grows")
    args = parser.parse_args()
    if not 1 <= args.port <= 65535:
        parser.error("Port must be 1..65535")
    if args.check and args.follow:
        parser.error("Choose either --check or --follow")
    snapshot = CaptureFollower(args.capture_dir) if args.follow else load_snapshot(args.capture_dir)
    if args.check:
        print(json.dumps({"events": len(snapshot["events"]),
                          "reasons": [event["reason"] for event in snapshot["events"]]}))
        return
    token = load_or_create_token(TOKEN_FILE)
    server = ThreadingHTTPServer(("127.0.0.1", args.port),
                                 make_handler(snapshot, token, "selected private capture"))
    print(f"NEXUS: http://127.0.0.1:{server.server_port}/", flush=True)
    print(f"Username: nexus; password is stored at {TOKEN_FILE}", flush=True)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()


if __name__ == "__main__":
    main()
