"""Synthetic serial chunks prove the capture reader does not replay or hide bytes."""

import contextlib
import io
import json
import sys
import tempfile
import unittest
from collections import deque
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
import spectre_session  # noqa: E402


class CaptureReaderTests(unittest.TestCase):
    def test_chunk_split_damage_and_complete_events_are_preserved(self):
        clock = SimpleNamespace(now=0.0)

        class FakePort:
            def __init__(self):
                self.is_open = False
                self.dtr = self.rts = False
                self.chunks = deque([
                    b"\xffbad\n" * 4 + b"[SPECTRE] idle radio=off;",
                    b" synthetic\n[CORE] READY\n",
                ])
                self.delivered = bytearray()
                self.commands = []

            @property
            def in_waiting(self):
                return len(self.chunks[0]) if self.chunks else 0

            def open(self):
                self.is_open = True

            def close(self):
                self.is_open = False

            def flush(self):
                pass

            def write(self, data):
                self.commands.append(data)
                if data.startswith(b"SCOPE "):
                    self.chunks.append(b"[SPECTRE] scope_set channel=6 ssid_len=9\n")
                elif data == b"START\n":
                    self.chunks.append(b"[SPECTRE] end=complete windows=3/3\n")
                    self.chunks.append(b"[SENTINEL] event reason=known_ap_not_seen\n")
                elif data == b"EVENTS\n":
                    self.chunks.append(b"[SENTINEL] stored_events=1/4\n")
                    self.chunks.append(b"[SENTINEL] event reason=known_ap_not_seen\n")
                return len(data)

            def read(self, size):
                clock.now += 0.005 if self.chunks else 0.1
                if not self.chunks:
                    return b""
                chunk = self.chunks.popleft()
                if len(chunk) > size:
                    self.chunks.appendleft(chunk[size:])
                    chunk = chunk[:size]
                self.delivered.extend(chunk)
                return chunk

        fake = FakePort()
        root = (Path(__file__).resolve().parents[1] / ".cache" / "verification")
        root.mkdir(parents=True, exist_ok=True)
        with tempfile.TemporaryDirectory(dir=root) as temporary:
            output = Path(temporary) / "capture"
            args = SimpleNamespace(port="COM9", bssid="02:10:20:30:40:50", channel=6,
                                   ssid="synthetic", baseline_channel=None,
                                   stop_after_first_window=False, events=True, output=str(output))
            identity = SimpleNamespace(device="COM9", vid=0x10C4, pid=0xEA60)
            with patch("serial.Serial", return_value=fake), \
                    patch("serial.tools.list_ports.comports", return_value=[identity]), \
                    patch("spectre_session.time.perf_counter", side_effect=lambda: clock.now), \
                    contextlib.redirect_stdout(io.StringIO()):
                result = spectre_session.run(args)
            summary = json.loads((output / "capture_summary.json").read_text())
            raw = (output / "serial.raw").read_bytes()
            lines = [json.loads(line)["text"] for line in
                     (output / "serial.jsonl").read_text(encoding="utf-8").splitlines()]
        self.assertEqual(result, 0)
        self.assertEqual(summary["phase"], "complete")
        self.assertEqual((summary["events_expected"], summary["events_seen"]), (1, 1))
        self.assertEqual(raw, fake.delivered)
        self.assertEqual(lines, [line.rstrip(b"\r").decode("utf-8", errors="replace")
                                 for line in raw.split(b"\n")[:-1]])
        self.assertEqual(sum("\ufffd" in line for line in lines), 4)
        self.assertEqual(sum("\ufffd" in line for line in lines[lines.index("[CORE] READY"):]), 0)
        self.assertEqual(fake.commands[-1], b"EVENTS\n")
        self.assertFalse(fake.is_open)
        self.assertLess(lines.index("[CORE] READY"), len(lines) - 1)


if __name__ == "__main__":
    unittest.main()
