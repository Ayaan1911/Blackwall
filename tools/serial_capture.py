"""Bounded USB serial evidence capture; no radio or peripheral operations."""
import argparse
import hashlib
import json
import re
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

HEARTBEAT = re.compile(r"^\[CORE\] uptime_ms=(\d+) free_heap=(\d+) min_heap=(\d+)$")
FAULT = re.compile(r"brownout|watchdog|guru meditation|panic|rst:|boot:|BLACKWALL.*Phase 1|\[CORE\] READY", re.I)


def analyze(events, ready_at, ended_at, requested_seconds):
    """Report observed uptime gaps without attributing serial corruption to the CPU."""
    ready_index = next((i for i, e in enumerate(events)
                        if ready_at is not None and e["text"] == "[CORE] READY"), None)
    startup = [] if ready_index is None else [e["text"] for e in events[:ready_index + 1]]
    # Sequence order matters: READY and a later reset can share a host timestamp.
    runtime = [] if ready_index is None else events[ready_index + 1:]
    corrupted = [e for e in runtime if "\ufffd" in e["text"]]
    beats = []
    faults = []
    for event_index, event in enumerate(runtime):
        match = HEARTBEAT.fullmatch(event["text"])
        if match:
            uptime, free_heap, min_heap = map(int, match.groups())
            beats.append(dict(host_s=event["host_s"], uptime_ms=uptime,
                              free_heap=free_heap, min_heap=min_heap, event_index=event_index))
        elif FAULT.search(event["text"]):
            faults.append(event)
    observed_gaps, host_delays, nonmonotonic = [], [], []
    intervals = []
    for previous, current in zip(beats, beats[1:]):
        device_ms = current["uptime_ms"] - previous["uptime_ms"]
        host_ms = (current["host_s"] - previous["host_s"]) * 1000
        pair = dict(uptime_ms=current["uptime_ms"], device_ms=device_ms, host_ms=round(host_ms, 3))
        intervals.append(device_ms)
        if device_ms <= 0:
            nonmonotonic.append(pair)
        elif device_ms > 1500:
            between = runtime[previous["event_index"] + 1:current["event_index"]]
            pair["corrupted_records_between"] = sum("\ufffd" in e["text"] for e in between)
            observed_gaps.append(pair)
        if host_ms > 1500 and 0 < device_ms <= 1500:
            host_delays.append(pair)
    observed = 0 if ready_at is None else ended_at - ready_at
    first_delay = None if not beats else beats[0]["host_s"] - ready_at
    tail_delay = None if not beats else ended_at - beats[-1]["host_s"]
    settled = [b for b in beats if b["host_s"] >= (ready_at or 0) + requested_seconds / 2]
    heap = {}
    for field in ("free_heap", "min_heap"):
        values = [b[field] for b in beats]
        late = [b[field] for b in settled]
        heap[field] = dict(first=values[0] if values else None, last=values[-1] if values else None,
                           minimum=min(values) if values else None, maximum=max(values) if values else None,
                           final_half_min=min(late) if late else None,
                           final_half_max=max(late) if late else None)
    # Conservative automatic heap verdict: variable heaps require human review.
    heap_constant = bool(settled) and all(heap[f]["final_half_min"] == heap[f]["final_half_max"]
                                         for f in heap)
    gates = dict(startup_banner=any(s.startswith("BLACKWALL") and "Phase 1 smoke" in s for s in startup),
                 chip_and_flash=any("[CORE] chip=ESP32-D0WD-V3 " in s and "flash_bytes=4194304" in s for s in startup),
                 ready=ready_index is not None,
                 ten_minutes=observed >= 600 and requested_seconds >= 600,
                 heartbeat_coverage=bool(beats) and first_delay <= 1.5 and tail_delay <= 1.5
                                    and len(beats) >= int(requested_seconds) - 1,
                 device_uptime_monotonic=bool(beats) and not nonmonotonic,
                 no_observed_uptime_gaps=bool(beats) and not observed_gaps,
                 no_corrupted_serial_lines=not corrupted,
                 no_runtime_reset_or_fault=not faults,
                 heap_stable=heap_constant)
    return dict(result="PASS" if all(gates.values()) else "INCOMPLETE_OR_FAIL", gates=gates,
                runtime_seconds=observed, heartbeat_count=len(beats),
                first_heartbeat_delay_s=first_delay, final_heartbeat_age_s=tail_delay,
                device_interval_ms=dict(minimum=min(intervals) if intervals else None,
                                        maximum=max(intervals) if intervals else None),
                observed_uptime_gaps_over_1500ms=observed_gaps, nonmonotonic_uptime=nonmonotonic,
                corrupted_serial_lines=corrupted,
                host_delivery_delays_over_1500ms=host_delays,
                runtime_faults=faults, heap=heap, startup_lines=startup)


def capture(args):
    import serial
    from serial.tools import list_ports

    # Metadata enumeration only: never open Bluetooth or a guessed port.
    matching = [p for p in list_ports.comports() if p.device.upper() == args.port.upper()
                and p.vid == 0x10C4 and p.pid == 0xEA60]
    if len(matching) != 1:
        raise RuntimeError("Requested port is not a currently enumerated CP210x (10C4:EA60)")
    output = Path(args.output).resolve()
    output.mkdir(parents=True, exist_ok=False)
    started_utc = datetime.now(timezone.utc).isoformat()
    script_sha256 = hashlib.sha256(Path(__file__).read_bytes()).hexdigest()
    events, ready_at, error = [], None, None
    # Windows Python's monotonic() may tick only every 15.625 ms. This clock
    # gives finer host delivery timestamps without changing captured bytes.
    started = time.perf_counter()
    port = serial.Serial(port=None, baudrate=115200, timeout=0.2, write_timeout=1)
    port.dtr = False
    port.rts = False
    port.port = args.port
    try:
        with (output / "serial.raw").open("wb") as raw, \
                (output / "serial.jsonl").open("w", encoding="utf-8") as timed, \
                (output / "serial.txt").open("w", encoding="utf-8") as readable:
            port.open()
            if args.reset_on_open:
                # Same EN/RTS hard-reset convention as esptool; excluded before READY.
                port.rts = True
                time.sleep(0.1)
                port.rts = False
            print("Capture open at 115200; waiting up to 60s for startup/READY.", flush=True)
            pending = bytearray()
            deadline = started + 60
            next_progress = started + 30
            while time.perf_counter() < deadline:
                port.timeout = min(0.2, max(0.001, deadline - time.perf_counter()))
                chunk = port.read(min(max(port.in_waiting, 1), 4096))
                now = time.perf_counter()
                if chunk:
                    raw.write(chunk)
                    raw.flush()
                    pending.extend(chunk)
                    while b"\n" in pending:
                        line, _, pending = pending.partition(b"\n")
                        text = line.rstrip(b"\r").decode("utf-8", errors="replace")
                        event = dict(host_s=now - started, text=text)
                        events.append(event)
                        timed.write(json.dumps(event) + "\n")
                        readable.write(text + "\n")
                        if ready_at is None:
                            print(text, flush=True)
                        if text == "[CORE] READY" and ready_at is None:
                            ready_at = now - started
                            deadline = now + args.seconds
                            print(f"Stability window started: {args.seconds}s (startup reset excluded).", flush=True)
                    timed.flush()
                    readable.flush()
                    if len(pending) > 65536:
                        raise RuntimeError("Serial line exceeded 64 KiB; aborting bounded capture")
                if now >= next_progress:
                    elapsed = 0 if ready_at is None else now - started - ready_at
                    last = next((e["text"] for e in reversed(events) if HEARTBEAT.fullmatch(e["text"])), "no heartbeat")
                    print(f"Progress {elapsed:.1f}/{args.seconds}s: {last}", flush=True)
                    next_progress = now + 30
            if pending:
                readable.write(pending.decode("utf-8", errors="replace"))
            if ready_at is None:
                error = "No READY within 60s; tap EN/RESET during a fresh capture."
    except (Exception, KeyboardInterrupt) as exc:
        error = f"{type(exc).__name__}: {exc}"
    finally:
        ended_at = time.perf_counter() - started
        port.close()
    summary = analyze(events, ready_at, ended_at, args.seconds)
    summary.update(started_utc=started_utc, port=args.port, baud=115200,
                   requested_seconds=args.seconds, startup_reset_requested=args.reset_on_open,
                   error=error, port_closed=not port.is_open,
                   capture_script_sha256=script_sha256)
    if error:
        summary["result"] = "ERROR"
    summary["evidence_sha256"] = {p.name: hashlib.sha256(p.read_bytes()).hexdigest()
                                  for p in output.iterdir() if p.is_file()}
    (output / "summary.json").write_text(json.dumps(summary, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(summary, indent=2), flush=True)
    return 0 if summary["result"] == "PASS" else 1


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--port", required=True, type=str.upper)
    parser.add_argument("--seconds", type=int, default=600)
    parser.add_argument("--output", required=True)
    parser.add_argument("--reset-on-open", action="store_true")
    args = parser.parse_args()
    if not re.fullmatch(r"COM[1-9][0-9]*", args.port) or not 1 <= args.seconds <= 3600:
        parser.error("Use a detected COM port and a duration from 1 to 3600 seconds")
    return capture(args)


if __name__ == "__main__":
    sys.exit(main())
