# NEXUS local snapshot viewer

NEXUS reads a completed `tools/spectre_session.py` capture that contains the
firmware's `EVENTS` response. It imports the latest complete four-slot ring
snapshot from that file. It does not open the ESP32 serial port or send commands.

From the project root, point it at a private capture directory under
`.cache/verification/`:

```powershell
$privateCapture = 'D:\Projects\BLACKWALL\.cache\verification\your-capture-folder'
.\.tools\venv\Scripts\python.exe tools\nexus.py --capture-dir $privateCapture --check
.\.tools\venv\Scripts\python.exe tools\nexus.py --capture-dir $privateCapture
```

Open the printed `http://127.0.0.1:8765/` URL. Use `nexus` as the username and
read the generated password from `.cache/nexus/token` on this computer. The
token stays in the ignored project cache. Stop the server with Ctrl+C.

The page shows a timeline ordered by ring position and device uptime. Links
provide redacted JSON and CSV for the same snapshot. Identity strings are
discarded during import; the view and exports use `scoped_ap` instead. Every
route requires the local access token, including unknown routes. The server
binds only `127.0.0.1` and has no write or radio controls.

This checkpoint is a snapshot viewer. Firmware now persists the ring and
baseline in validated NVS, but NEXUS does not yet provide live updates, cooldown,
an OLED/dashboard agreement check, or a reboot recovery guarantee. A not-seen
event describes sampled coverage and does not prove an attack or continuous
absence. Keep the raw capture directory private.
