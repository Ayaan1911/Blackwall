# BLACKWALL

Defensive firmware for a classic ESP32, built one verified milestone at a time.
This is an Arduino/FreeRTOS application, not a new operating system kernel.

Start with [the roadmap](ROADMAP.md), [hardware checks](HARDWARE.md),
[the reuse audit](REUSE-AUDIT.md), and [current evidence](STATUS.md).
The original attendance repository has not been modified.

## Current milestone

Three independent smoke builds: serial-only (default), two-address I2C probe,
and provisional SSD1306 128x64 display. No wireless discovery, decoy services,
RFID authorization, servo movement, or buzzer output is implemented yet.

## Install on D:

Clone to `D:\Projects\BLACKWALL` as described in the root README. Keep private
flash backups outside tracked folders. Then, in Windows PowerShell:

```powershell
Set-Location 'D:\Projects\BLACKWALL'
.\tools\blackwall.ps1 Setup
.\tools\blackwall.ps1 Build
.\tools\blackwall.ps1 Ports
.\tools\blackwall.ps1 Probe -Port COM9
```

Use the port reported on your computer; COM9 is this session's observation.
Setup uses the existing PlatformIO Python 3.11 runtime to create a separate
environment inside this project. Alternatively supply `-Python 'path\python.exe'`
to Setup with another Python 3.11 installation. It pins PlatformIO Core 6.1.19.
The helper directs the new environment, packages, cache, libraries, temporary
files and build output into this project, so they reside on D: after the copy.
Run the helper in a fresh PowerShell window; its environment variables persist
in that window. Initial toolchain downloads need roughly 2 GB of free space.
If local script policy blocks this script, the explicit one-command invocation
below avoids changing the machine-wide policy:

```powershell
powershell.exe -NoProfile -ExecutionPolicy Bypass -File .\tools\blackwall.ps1 Setup
```

## Upload only after hardware checks

First confirm classic ESP32 and actual flash size using Probe; the board profile
provisionally assumes 4 MB flash. Disconnect all external modules for this test.
Upload replaces existing firmware; decide whether you need a private backup first.
For a 4 MB device, a private backup can be made before Upload:

```powershell
New-Item -ItemType Directory -Path .\private -Force | Out-Null
& .\.tools\venv\Scripts\python.exe .\.pio-core\packages\tool-esptoolpy\esptool.py --port COM9 --baud 115200 read_flash 0 0x400000 .\private\before-blackwall.bin
# Continue only if backup succeeded, or you intentionally choose to skip it.
.\tools\blackwall.ps1 Upload -Port COM9
.\tools\blackwall.ps1 Monitor -Port COM9
```

A backup can contain old credentials: keep it private. Do not run erase-flash,
uploadfs, or burn eFuses. Upload replaces firmware; it is not a secure erasure
of old data. Monitor uses 115200 baud; Ctrl+C releases the port. If the banner
was missed, tap EN/RESET once after opening Monitor.

Expected serial output includes `BLACKWALL`, chip/flash information,
`[CORE] READY`, and one uptime/free-heap line per second. Follow the acceptance
checks before adding the OLED.

```powershell
.\tools\blackwall.ps1 Build -Environment i2c_smoke
.\tools\blackwall.ps1 Upload -Environment i2c_smoke -Port COM9
.\tools\blackwall.ps1 Monitor -Port COM9
# After verifying wiring, ACK, display controller and resolution:
.\tools\blackwall.ps1 Build -Environment oled_smoke
.\tools\blackwall.ps1 Upload -Environment oled_smoke -Port COM9
.\tools\blackwall.ps1 Monitor -Port COM9
```

An ACK at 0x3c does not prove an SSD1306 is installed. `oled_smoke` sends commands
to 0x3c and assumes 128x64. A verified 0x3d SSD1306 needs `kAddress` changed in
`src/display_smoke.cpp`; a 128x32 or SH1106 display needs a matching configuration
or driver first. A software initialization message cannot verify visible pixels.

## Reuse and distribution

Only the small display adapter derives from the MIT attendance project.
Adafruit dependency versions are pinned; their notices are in `LICENSES/`.
Do not treat the Arduino framework's LGPL license as MIT: firmware distribution
also needs the framework/SDK and toolchain notice and source/relinking review.
This source package does not redistribute toolchain packages or firmware binaries.
