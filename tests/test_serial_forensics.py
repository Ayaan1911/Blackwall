"""Offline synthetic checks; no board, serial port, or real AP identifiers."""

import json
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
from serial_forensics import PRIVATE_ROOT, inspect_capture  # noqa: E402


def write_capture(directory, raw, texts):
    directory.mkdir()
    (directory / "serial.raw").write_bytes(raw)
    (directory / "serial.jsonl").write_text(
        "".join(json.dumps({"host_s": i / 10, "text": text}) + "\n"
                for i, text in enumerate(texts)), encoding="utf-8")


class SerialForensicsTests(unittest.TestCase):
    def test_raw_line_boundaries_and_ready_split_are_preserved(self):
        PRIVATE_ROOT.mkdir(parents=True, exist_ok=True)
        with tempfile.TemporaryDirectory(dir=PRIVATE_ROOT) as temporary:
            directory = Path(temporary) / "current"
            raw = b"old\nold\nrst:0x1\n[CORE] READY\n[CORE] uptime_ms=1\n"
            write_capture(directory, raw, ["old", "old", "rst:0x1", "[CORE] READY",
                                           "[CORE] uptime_ms=1"])
            result = inspect_capture(directory)
            self.assertTrue(result["raw_jsonl_exact"])
            self.assertEqual(result["ready_index"], 3)
            self.assertEqual(result["bytes_before_first_reset_marker"], 8)
            self.assertEqual(result["most_repeated_line_count"], 2)
            self.assertEqual(result["post_ready_damaged"], 0)
            self.assertEqual(result["trailing_bytes"], 0)

    def test_damage_remains_distinct_and_jsonl_duplication_is_detected(self):
        PRIVATE_ROOT.mkdir(parents=True, exist_ok=True)
        with tempfile.TemporaryDirectory(dir=PRIVATE_ROOT) as temporary:
            directory = Path(temporary) / "damaged"
            raw = b"\xff\n[CORE] READY\n\xfe\ntrailing"
            write_capture(directory, raw, ["\ufffd", "[CORE] READY", "\ufffd"])
            result = inspect_capture(directory)
            self.assertTrue(result["raw_jsonl_exact"])
            self.assertEqual(result["pre_ready_damaged"], 1)
            self.assertEqual(result["post_ready_damaged"], 1)
            self.assertEqual(result["trailing_bytes"], 8)
            write_capture_extra = directory / "serial.jsonl"
            with write_capture_extra.open("a", encoding="utf-8") as output:
                output.write(json.dumps({"host_s": 1, "text": "duplicate"}) + "\n")
            self.assertFalse(inspect_capture(directory)["raw_jsonl_exact"])

    def test_repeated_fragment_can_equal_previous_capture_tail(self):
        PRIVATE_ROOT.mkdir(parents=True, exist_ok=True)
        with tempfile.TemporaryDirectory(dir=PRIVATE_ROOT) as temporary:
            root = Path(temporary)
            previous, current = root / "previous", root / "current"
            write_capture(previous, b"[CORE] READY\nprefix fragment\n",
                          ["[CORE] READY", "prefix fragment"])
            write_capture(current, b"fragment\nfragment\nrst:0x1\n[CORE] READY\n",
                          ["fragment", "fragment", "rst:0x1", "[CORE] READY"])
            result = inspect_capture(current, previous)
            self.assertTrue(result["repeated_line_equals_previous_tail_fragment"])
            self.assertEqual(result["most_repeated_line_count"], 2)


if __name__ == "__main__":
    unittest.main()
