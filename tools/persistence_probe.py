"""Private read-only reboot probe for SENTINEL NVS and the event ring.

Opening the port resets the board. Only PERSIST TEST, EVENTS and a synthetic
conflicting SCOPE are sent; no Wi-Fi session is started.
"""
import argparse
import json
import re
import time
from pathlib import Path


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--port", required=True)
    parser.add_argument("--output", required=True)
    parser.add_argument("--initial", action="store_true",
                        help="Check an empty NVS restore and synthetic self-test only")
    args = parser.parse_args()
    root = (Path(__file__).resolve().parents[1] / ".cache" / "verification").resolve()
    output = Path(args.output).resolve()
    if not output.is_relative_to(root):
        parser.error("Output must be under ignored .cache/verification")
    if not re.fullmatch(r"COM[1-9][0-9]*", args.port.upper()):
        parser.error("Invalid COM port")
    import serial
    from serial.tools import list_ports
    matches = [p for p in list_ports.comports() if p.device.upper() == args.port.upper()
               and p.vid == 0x10C4 and p.pid == 0xEA60]
    if len(matches) != 1:
        raise RuntimeError("Selected port is not a unique CP210x")
    output.mkdir(parents=True, exist_ok=False)
    port = serial.Serial(port=None, baudrate=115200, timeout=0.1, write_timeout=1)
    port.dtr = port.rts = False
    port.port = args.port.upper()
    lines = []
    pending = bytearray()
    commands = []
    deadline = time.monotonic() + 15
    try:
        with (output / "serial.raw").open("wb") as raw:
            port.open()
            port.rts = True
            time.sleep(0.1)
            port.rts = False
            while time.monotonic() < deadline:
                chunk = port.read(min(max(port.in_waiting, 1), 4096))
                if chunk:
                    raw.write(chunk)
                    raw.flush()
                    pending.extend(chunk)
                if len(pending) > 65536:
                    raise RuntimeError("Serial line exceeded 64 KiB")
                while b"\n" in pending:
                    raw_line, _, pending = pending.partition(b"\n")
                    line = raw_line.rstrip(b"\r").decode("utf-8", errors="replace")
                    lines.append(line)
                    if line == "[CORE] READY" and not commands:
                        port.write(b"PERSIST TEST\n")
                        commands.append("PERSIST TEST")
                    elif line == "[SENTINEL] persistence_selftest=pass" and args.initial:
                        deadline = time.monotonic() + 0.5
                    elif line == "[SENTINEL] persistence_selftest=pass" and len(commands) == 1:
                        port.write(b"EVENTS\n")
                        commands.append("EVENTS")
                    elif line.startswith("[SENTINEL] stored_events=") and len(commands) == 2:
                        port.write(b"SCOPE 02:00:00:00:00:02 6 synthetic-other\n")
                        commands.append("synthetic conflicting SCOPE")
                    elif line == "[SENTINEL] error=baseline_identity_locked_clear_required" and len(commands) == 3:
                        port.write(b"EVENTS\n")
                        commands.append("EVENTS again")
                        deadline = time.monotonic() + 1
        (output / "serial.lines.json").write_text(json.dumps(lines, indent=2) + "\n", encoding="utf-8")
    finally:
        port.close()
    restore = [line for line in lines if line.startswith("[SENTINEL] persistence_restore=")]
    counts = [line for line in lines if line.startswith("[SENTINEL] stored_events=")]
    summary = {"restore": restore[-1] if restore else None,
               "selftest_pass": "[SENTINEL] persistence_selftest=pass" in lines,
               "identity_locked": "[SENTINEL] error=baseline_identity_locked_clear_required" in lines,
               "event_counts": counts,
               "ready_seen": "[CORE] READY" in lines,
               "port_closed": not port.is_open,
               "damaged_lines": sum("\ufffd" in line for line in lines)}
    (output / "summary.json").write_text(json.dumps(summary, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(summary, indent=2))
    if args.initial:
        return 0 if (summary["restore"] == "[SENTINEL] persistence_restore=absent" and
                     summary["selftest_pass"] and summary["ready_seen"] and
                     summary["port_closed"]) else 1
    return 0 if (summary["restore"] and "=ok " in summary["restore"] and
                 summary["selftest_pass"] and summary["identity_locked"] and
                 len(counts) >= 2 and counts[0] == counts[-1] and
                 summary["port_closed"]) else 1


if __name__ == "__main__":
    raise SystemExit(main())
