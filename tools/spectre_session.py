"""Capture one explicitly scoped SPECTRE session on a single CP210x port.

Raw serial evidence and the scope belong only in an ignored local output folder.
"""

import argparse
import json
import re
import sys
import time
from datetime import datetime, timezone
from pathlib import Path


def run(args):
    import serial
    from serial.tools import list_ports

    ports = [p for p in list_ports.comports() if p.device.upper() == args.port
             and p.vid == 0x10C4 and p.pid == 0xEA60]
    if len(ports) != 1:
        raise RuntimeError("The selected port is not a unique CP210x (10C4:EA60)")
    output = Path(args.output).resolve()
    private_root = (Path(__file__).resolve().parents[1] / ".cache" / "verification").resolve()
    if not output.is_relative_to(private_root):
        raise RuntimeError("Evidence output must be inside this project's ignored .cache/verification directory")
    output.mkdir(parents=True, exist_ok=False)
    started_utc = datetime.now(timezone.utc).isoformat()
    # On the D:-local Windows Python, monotonic() uses a 15.625 ms tick while
    # perf_counter() uses QueryPerformanceCounter. Keep host timestamps honest.
    started = time.perf_counter()
    events = []
    pending = bytearray()
    phase = "ready"
    spectre_idle_seen = False
    stop_sent_at_host_s = None
    events_expected = None
    events_seen = 0
    error = None
    port = serial.Serial(port=None, baudrate=115200, timeout=0.1, write_timeout=1)
    port.dtr = False
    port.rts = False
    port.port = args.port
    try:
        with (output / "serial.raw").open("wb") as raw, \
                (output / "serial.jsonl").open("w", encoding="utf-8") as timed:
            port.open()
            port.rts = True
            time.sleep(0.1)
            port.rts = False
            deadline = time.perf_counter() + 12
            while time.perf_counter() < deadline:
                chunk = port.read(min(max(port.in_waiting, 1), 4096))
                now = time.perf_counter()
                if chunk:
                    raw.write(chunk)
                    raw.flush()
                    pending.extend(chunk)
                if len(pending) > 65536:
                    raise RuntimeError("Serial line exceeded 64 KiB")
                while b"\n" in pending:
                    line, _, pending = pending.partition(b"\n")
                    value = line.rstrip(b"\r").decode("utf-8", errors="replace")
                    event = {"host_s": round(now - started, 3), "text": value}
                    events.append(event)
                    timed.write(json.dumps(event) + "\n")
                    timed.flush()
                    if value.startswith("[SPECTRE] idle radio=off;"):
                        spectre_idle_seen = True
                    if phase == "ready" and value == "[CORE] READY":
                        if not spectre_idle_seen:
                            raise RuntimeError("Uploaded firmware did not announce SPECTRE idle; no scope sent")
                        port.write(f"SCOPE {args.bssid} {args.channel} {args.ssid}\n".encode("utf-8"))
                        port.flush()
                        phase = "scope"
                        deadline = now + 5
                    elif phase == "scope" and value.startswith("[SPECTRE] scope_set "):
                        if args.baseline_channel is not None:
                            port.write(f"BASELINE {args.baseline_channel}\n".encode("ascii"))
                            phase = "baseline"
                        else:
                            port.write(b"START\n")
                            phase = "session"
                        port.flush()
                        deadline = now + (5 if phase == "baseline" else 15)
                    elif phase == "baseline" and value.startswith("[SENTINEL] baseline_set "):
                        port.write(b"START\n")
                        port.flush()
                        phase = "session"
                        deadline = now + 15
                    elif (phase == "session" and args.stop_after_first_window
                          and value.startswith("[SPECTRE] window=1 ")):
                        port.write(b"STOP\n")
                        port.flush()
                        stop_sent_at_host_s = round(now - started, 3)
                        phase = "stopping"
                        deadline = now + 5
                    elif phase in ("session", "stopping") and value.startswith("[SPECTRE] end="):
                        if args.baseline_channel is not None or args.events:
                            port.write(b"EVENTS\n")
                            port.flush()
                            phase = "events"
                            deadline = now + 3
                        else:
                            phase = "complete"
                            deadline = now + 1.2
                    elif phase == "events" and value.startswith("[SENTINEL] stored_events="):
                        marker = re.fullmatch(r"\[SENTINEL\] stored_events=([0-4])/4", value)
                        if marker:
                            events_expected = int(marker[1])
                            if events_expected == 0:
                                phase = "complete"
                                deadline = now + 0.3
                    elif (phase == "events" and events_expected is not None and
                          value.startswith("[SENTINEL] event ")):
                        events_seen += 1
                        if events_seen == events_expected:
                            phase = "complete"
                            deadline = now + 0.3
            if phase != "complete":
                error = f"Capture stopped in phase {phase} before completion"
            if pending:
                (output / "serial.trailing").write_bytes(pending)
    except (Exception, KeyboardInterrupt) as exc:
        error = f"{type(exc).__name__}: {exc}"
    finally:
        port.close()
    ready_index = next((i for i, event in enumerate(events)
                        if event["text"] == "[CORE] READY"), None)
    summary = {"started_utc": started_utc, "port": args.port, "baud": 115200,
               "phase": phase, "error": error, "port_closed": not port.is_open,
               "host_elapsed_s": round(time.perf_counter() - started, 3),
               "stop_sent_at_host_s": stop_sent_at_host_s,
               "events_expected": events_expected, "events_seen": events_seen,
               "line_count": len(events),
               "pre_ready_lines": ready_index,
               "from_ready_lines": None if ready_index is None else len(events) - ready_index,
               "damaged_lines": sum("\ufffd" in e["text"] for e in events)}
    (output / "capture_summary.json").write_text(json.dumps(summary, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(summary, indent=2))
    print(f"Private evidence: {output}")
    return 0 if not error else 1


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--port", required=True, type=str.upper)
    parser.add_argument("--bssid", required=True, type=str.lower)
    parser.add_argument("--channel", required=True, type=int)
    parser.add_argument("--baseline-channel", type=int)
    parser.add_argument("--ssid", required=True)
    parser.add_argument("--output", required=True)
    parser.add_argument("--stop-after-first-window", action="store_true")
    parser.add_argument("--events", action="store_true",
                        help="Request the bounded EVENTS ring after the session")
    args = parser.parse_args()
    if not re.fullmatch(r"COM[1-9][0-9]*", args.port):
        parser.error("Use an enumerated COM port")
    if not re.fullmatch(r"[0-9a-f]{2}(:[0-9a-f]{2}){5}", args.bssid):
        parser.error("Use a colon-separated BSSID")
    if args.channel not in range(1, 14) or not 1 <= len(args.ssid.encode("utf-8")) <= 32:
        parser.error("Channel or SSID is outside firmware limits")
    if args.baseline_channel is not None and args.baseline_channel not in range(1, 14):
        parser.error("Baseline channel is outside firmware limits")
    return run(args)


if __name__ == "__main__":
    sys.exit(main())
