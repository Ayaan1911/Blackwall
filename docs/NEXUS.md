# NEXUS local timeline

NEXUS reads a completed `tools/spectre_session.py` capture that contains the
firmware's `EVENTS` response. It imports the latest complete four-slot ring
snapshot from that file. It does not open the ESP32 serial port or send commands.
With `--follow`, NEXUS also reads the same private `serial.jsonl` as it grows.
The page refreshes every two seconds; JSON and CSV reflect the latest complete
`EVENTS` snapshot when requested. A partial snapshot leaves the previous valid
timeline in place. Duplicate snapshots do not add duplicate events. Malformed
lines, file replacement/truncation and capture completion are shown through a
bounded capture state; the last valid timeline remains available. The follower
stops reading at 2 MB or 20,000 lines per file and retains only four redacted
events, four pending events and one bounded partial line.

From the project root, point it at a private capture directory under
`.cache/verification/`:

```powershell
$privateCapture = 'D:\Projects\BLACKWALL\.cache\verification\your-capture-folder'
.\.tools\venv\Scripts\python.exe tools\nexus.py --capture-dir $privateCapture --check
.\.tools\venv\Scripts\python.exe tools\nexus.py --capture-dir $privateCapture
```

To watch a new capture, choose a **new, not yet created** private folder and
start the viewer first:

```powershell
$privateCapture = 'D:\Projects\BLACKWALL\.cache\verification\new-session'
.\.tools\venv\Scripts\python.exe tools\nexus.py --capture-dir $privateCapture --follow
```

An operator must separately run an authorized, bounded `spectre_session.py`
capture with `--events --output $privateCapture` and the current CP210x port,
SSID, BSSID and channel. With an existing persisted baseline, omit
`--baseline-channel`; use `--events` to request the ring after that one session.
The capture helper owns the serial port and sends the firmware commands. NEXUS
only reads its ignored local file. The capture start time shows as `pending`
until the helper writes its completion summary. The static `--check` command
still requires a completed successful capture.

Do not reuse a capture folder or commit its raw files or AP identifiers.

Open the printed `http://127.0.0.1:8765/` URL. Use `nexus` as the username and
read the generated password from `.cache/nexus/token` on this computer. The
token stays in the ignored project cache. Stop the server with Ctrl+C.

The page shows a timeline ordered by ring position and device uptime. Links
provide redacted JSON and CSV for the same snapshot. Identity strings are
discarded during import; the view and exports use `scoped_ap` instead. Every
route requires the local access token, including unknown routes. The server
binds only `127.0.0.1` and has no write or radio controls.

Firmware persists the ring and baseline in validated NVS. SENTINEL also has a
five-minute alert cooldown; normal `known_ap_seen` observations remain evidence
and do not become alerts. NEXUS shows completed event snapshots, but does not
yet display the volatile suppression count. One OLED scan summary matched
NEXUS-compatible window, seen, coverage and error values; alert reason and
ring count are not shown on the OLED.
The follower has synthetic host tests and one bounded live board capture that
verified a complete redacted timeline update. Reboot recovery of the viewer
has not been tested. A not-seen event describes
sampled coverage and does not prove an attack or continuous absence. Keep the
raw capture directory private.
