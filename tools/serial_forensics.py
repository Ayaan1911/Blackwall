"""Offline, redacted checks of private serial.raw and serial.jsonl evidence."""

import argparse
import collections
import hashlib
import json
from pathlib import Path


PRIVATE_ROOT = (Path(__file__).resolve().parents[1] / ".cache" / "verification").resolve()


def _private(path):
    directory = Path(path).resolve()
    if not directory.is_relative_to(PRIVATE_ROOT):
        raise ValueError("Capture must stay in ignored .cache/verification")
    return directory


def inspect_capture(path, previous=None):
    directory = _private(path)
    raw = (directory / "serial.raw").read_bytes()
    records = [json.loads(line) for line in
               (directory / "serial.jsonl").read_text(encoding="utf-8").splitlines()]
    raw_lines = raw.split(b"\n")
    complete = raw_lines[:-1]
    decoded = [line.rstrip(b"\r").decode("utf-8", errors="replace") for line in complete]
    texts = [item["text"] for item in records]
    ready = next((i for i, value in enumerate(texts) if value == "[CORE] READY"), None)
    before = texts if ready is None else texts[:ready]
    after = [] if ready is None else texts[ready:]
    pre_raw = complete[:len(before)]
    common, repeats = collections.Counter(pre_raw).most_common(1)[0] if pre_raw else (b"", 0)
    first_reset = next((i for i, value in enumerate(before) if value.startswith("rst:")), None)
    same_time = collections.defaultdict(lambda: [0, 0])
    for item, line in zip(records[:len(before)], pre_raw):
        bucket = same_time[item["host_s"]]
        bucket[0] += 1
        bucket[1] += len(line) + 1
    result = {
        "raw_sha256": hashlib.sha256(raw).hexdigest(),
        "raw_bytes": len(raw), "raw_complete_lines": len(complete),
        "jsonl_lines": len(texts), "raw_jsonl_exact": decoded == texts,
        "trailing_bytes": len(raw_lines[-1]), "ready_index": ready,
        "pre_ready_damaged": sum("\ufffd" in value for value in before),
        "post_ready_damaged": sum("\ufffd" in value for value in after),
        "pre_ready_bytes": sum(len(line) + 1 for line in pre_raw),
        "bytes_before_first_reset_marker": None if first_reset is None else
            sum(len(line) + 1 for line in pre_raw[:first_reset]),
        "pre_ready_host_span_s": None if len(before) < 2 else
            round(records[len(before) - 1]["host_s"] - records[0]["host_s"], 3),
        "max_bytes_one_host_timestamp": max((value[1] for value in same_time.values()), default=0),
        "most_repeated_line_count": repeats, "most_repeated_line_bytes": len(common),
        "most_repeated_line_invalid_utf8": "\ufffd" in common.decode("utf-8", errors="replace"),
        "pre_ready_reset_markers": sum(value.startswith("rst:") for value in before),
        "post_ready_reset_markers": sum(value.startswith("rst:") for value in after),
    }
    if previous is not None:
        prior = (_private(previous) / "serial.raw").read_bytes()
        result["repeated_line_equals_previous_tail_fragment"] = bool(
            common and prior.endswith(common + b"\n"))
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--capture-dir", required=True)
    parser.add_argument("--previous-capture-dir")
    args = parser.parse_args()
    print(json.dumps(inspect_capture(args.capture_dir, args.previous_capture_dir), indent=2))


if __name__ == "__main__":
    main()
