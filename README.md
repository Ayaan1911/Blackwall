# BLACKWALL

An ESP32-based defensive monitoring and edge intelligence project, built one
verified phase at a time.

BLACKWALL is modular firmware on the ESP32's existing Arduino/FreeRTOS foundation.
The name is inspired by Cyberpunk; this project is neither a new operating system
nor a network traffic-blocking firewall.

## Current state

**Phase 0/1 smoke groundwork verified; next: CORE stabilization and SPECTRE MVP.**

- Reference board identified by an owner-run esptool query: classic
  **ESP32-D0WD-V3, revision 3.1, 4 MB flash**.
- Three environments prepared: USB serial heartbeat, targeted OLED I2C probe,
  and provisional SSD1306 display test.
- ESP32 platform and display dependencies pinned; selected reuse documented.
- Compilation and physical acceptance are tracked separately in
  [STATUS](docs/STATUS.md). Prepared source is not a completed hardware test.

The serial and OLED bench gates have passed. Wireless discovery, anomaly scoring,
dashboard, lab modes, cryptographic approval, ML and actuators remain planned.
See [PROGRESS](docs/PROGRESS.md) for the current verified state.

## Planned modules

| Module | Purpose |
| --- | --- |
| CORE | Scheduling, validated configuration, bounded logs and health |
| SPECTRE | Authorized 2.4 GHz Wi-Fi discovery and channel estimates |
| PHANTOM | BLE advertisement diagnostics and own-device presence |
| TRACE | Health checks for explicitly configured services |
| WATCHTOWER | Bounded lab management-frame counts |
| CHAOS | Safe fault simulation against owned software services |
| SENTINEL | Baselines, explainable anomaly scores and eventual on-device ML |
| GHOST | Harmless decoy services on an isolated lab network |
| AEGIS | Signed, scoped approvals with deliberate local confirmation |
| NEXUS | Read-only telemetry and dashboard |

RFID UIDs will be presence/identification hints, not authorization secrets.
The initial firmware does not start radios or initialize servo, buzzer or RFID.

## Get started

Use a classic ESP32 and a data-capable USB cable. Start with external modules
disconnected. Verify your actual chip/flash before uploading.

For a new checkout on Windows PowerShell:

```powershell
New-Item -ItemType Directory -Path 'D:\Projects' -Force | Out-Null
Set-Location 'D:\Projects'
git clone https://github.com/Ayaan1911/Blackwall.git BLACKWALL
Set-Location BLACKWALL
powershell.exe -NoProfile -ExecutionPolicy Bypass -File .\tools\blackwall.ps1 Setup
powershell.exe -NoProfile -ExecutionPolicy Bypass -File .\tools\blackwall.ps1 Build
```

Already have a working folder? Follow [the Git workflow](docs/WORKFLOW.md)
instead of cloning over it. Setup uses Python 3.11 and keeps new tools, packages,
caches and builds inside the project. It can reuse an existing PlatformIO Python
runtime or accept an explicit `-Python` path.

Read [the bench guide](docs/GETTING-STARTED.md) before Probe/Upload/Monitor.
The default environment is `serial_smoke`; `i2c_smoke` and `oled_smoke` are opt-in.
Verify OLED controller/address/geometry first. **Leave the servo disconnected
until its power supply and wiring are verified.**

## Development and verification

- [Product scope and module behavior](docs/PRODUCT_SPEC.md)
- [Current progress and next milestone](docs/PROGRESS.md)
- [Phased roadmap and acceptance tests](docs/ROADMAP.md)
- [Third-party candidate screen](docs/THIRD_PARTY_AUDIT.md)
- [Hardware and wiring gates](docs/HARDWARE.md)
- [Source, license and compatibility audit](docs/REUSE-AUDIT.md)
- [Evidence and outstanding checks](docs/STATUS.md)
- [Commit/push workflow for each phase](docs/WORKFLOW.md)
- [Change history](CHANGELOG.md)
- [GitHub firmware compile checks](https://github.com/Ayaan1911/Blackwall/actions)

CI compiles the three environments on Ubuntu. It does not upload to hardware or
prove OLED output, electrical safety, radio behavior or security effectiveness.

## Scope and reuse

Use only on owned or explicitly authorized systems. Planned discovery is bounded
and metadata-only; no credential collection, broad network scans, deauthentication,
packet injection or device impersonation is included. GHOST requires an isolated lab.

The OLED adapter is adapted from the author's MIT-licensed
[ESP32 RFID Attendance System](https://github.com/Ayaan1911/ESP32-RFID-Attendance-System).
Only selected code is reused; the original repository remains independent.
Third-party notices are retained in [LICENSES](LICENSES/), with versions and
deferred candidates in the reuse audit. These notices do not assign a project-wide
license to all newly written BLACKWALL code.
