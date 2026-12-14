# Verification status

## OLED preparation — 2026-12-15 (IST)

Reviewed the owner's front/back OLED and ESP32 photographs. The OLED front is
printed `GND`, `VDD`, `SCK`, `SDA`; the back appears marked `RG0.96 IIC V2.0`.
Four soldered pins and the PCB marking support an I2C interface. A separately
documented board with this marking/pin order uses 3.3 V and SSD1306 128x64,
which justifies a provisional 3.3 V-only probe, not a confirmed controller or
geometry for this specimen. See HARDWARE for the evidence and mapping.

The existing `i2c_smoke` environment was rebuilt locally using the project
helper and passed. Build log: ignored `.cache/verification/build-i2c-physical-prep.log`.
No peripheral upload, I2C ACK, pixel observation or missing-display test is yet
claimed. The owner confirmed USB is unplugged and the servo, buzzer and RFID
are disconnected. OLED wiring is being guided one connection at a time; no
completed wiring or power-on confirmation has been received.

## USB serial retest — 2026-12-15 (IST)

The owner confirmed USB-only wiring with every external module disconnected and
reseated the USB cable directly into the laptop. Port enumeration again identified
COM9 as the CP210x adapter (VID:PID 10C4:EA60); Bluetooth ports were not opened.
The existing `serial_smoke` firmware was used without another build or upload.

`tools/blackwall.ps1 Capture -Port COM9 -DurationSeconds 600 -ResetOnOpen`
completed its bounded run. The deliberate startup reset was excluded from the
600.016-second window after `[CORE] READY`. During that window:

| Check | Observation | Result |
| --- | --- | --- |
| Startup | BLACKWALL banner; ESP32-D0WD-V3 rev 3; 4,194,304 flash bytes; `[CORE] READY` | Passed (esptool separately identifies revision 3.1) |
| Serial integrity | 600 complete heartbeat lines, zero corrupted runtime lines | Passed |
| Device continuity | Uptime 1,000 through 600,000 ms; all 599 intervals exactly 1,000 ms | Passed; no gap over 1.5 s |
| Host delivery | No host-only delay over 1.5 s; first heartbeat 0.641 s after READY, final heartbeat 0.375 s before deadline | Passed |
| Resets/faults | No runtime reset, watchdog, panic or brownout message | Passed |
| Heap | Free heap 350,492 bytes and minimum heap 345,124 bytes in every valid sample, including the final half | Passed |
| Cleanup | Port closed; capture error null | Passed |

The capture produced many partial lines before the deliberate reset and READY.
They remain in the raw log and are excluded only as startup data. Their cause is
unconfirmed. The prior failed 600-second capture and its ten damaged runtime
records remain preserved; the clean retest does not erase that observation or
prove which part of the earlier serial path caused it.

Private evidence is under `.cache/verification/serial-20261215-004720/`:
`serial.raw`, `serial.jsonl`, `serial.txt`, and `summary.json`. The summary's
three raw/timestamped file hashes were independently rechecked. Raw serial
SHA-256: `ae7dff2496caebb30eb5df11f612f12dc8e6cbdf079a26eb573cda619884053b`.
The source revision is `5284ee975d2739380ce868b3f12ab988fefa28f3`;
the uploaded firmware remains the previously recorded serial image with SHA-256
`f3a1d1ddfed118563a2606c861c081965aac8c6c0ec8f23839186e3dff7db58e`.

The owner reports OLED front labels, left to right: GND, VDD, SCK, SDA. These
identify printed pin names only. A back-side photo or product specification is
needed to establish supported supply voltage, controller and resolution before
wiring or a peripheral upload. The physical I2C, visible pixel and absent-display
recovery gates remain pending. Phase 1 is incomplete; no verification tag exists.

## Windows bench session — 2026-12-14/15 (IST)

This section preserves the earlier failed capture. The newer clean serial retest
above supersedes its serial acceptance status; Phase 1 remains incomplete until
OLED identity, visible output and absent-display recovery are verified.

| Check | Actual evidence | Status |
| --- | --- | --- |
| Local history | Attached the previously unversioned D: folder to `origin/main` at `daf0250bf0a6ebc09e22af4ad2af00146834eab1`; inspected differences before restoring reviewed published files with owner approval | Passed; original files preserved privately |
| Toolchain | Existing project Python 3.11.7, PlatformIO 6.1.19, Espressif32 7.0.1, Arduino 2.0.17, esptool 4.11.0, pyserial 3.5 | Reused on D: |
| Current USB port | Metadata enumeration found COM9, Silicon Labs CP210x, VID:PID 10C4:EA60 | Detected; Bluetooth ports were not opened |
| Chip/flash query | Helper Probe succeeded: ESP32-D0WD-V3 revision 3.1, flash manufacturer c4/device 6016, 4 MB | Passed in this agent session |
| USB-only condition | Owner explicitly confirmed only USB connected and all external modules disconnected before upload | Confirmed |
| Windows compilation | All three helper builds succeeded; source and binary hashes recorded below | Passed |
| Firmware upload | Helper uploaded `serial_smoke` to COM9 at 115200; esptool verified written data hashes and hard-reset the board | Passed |
| USB serial stability | 600.015 seconds after READY; 590 valid heartbeats plus 10 corrupted serial records; nine 2–3 second gaps between valid uptime records | Failed acceptance; cause unconfirmed |
| OLED identity/wiring | Owner will provide photos/specifications later | Pending; no peripheral firmware uploaded |
| OLED ACK/readable pixels/absent-display recovery | No physical tests performed | Pending |

The original local files were preserved under `.cache/verification/initial/`;
all 17 saved copies were checked against their originals with SHA-256 before
the owner approved restoration. No published history was reset or force-pushed.
Firmware source (`src/`, `include/`, `platformio.ini`) matches `daf0250bf`.
The new host capture utility does not change firmware behavior.

### Compilation and upload evidence

All commands used `tools/blackwall.ps1`; no Setup or dependency upgrade ran.
Upload required three missing filesystem packaging tools: existing compatible
copies were reused from the installed toolchain, with every copied file hash
verified, and placed on D:. These tools did not perform a filesystem upload.
The missing OLED libraries were downloaded at their existing exact pins into
D:-local `.pio/libdeps/`. The first network-blocked upload preparation and OLED
library download were stopped before any serial write or source compilation
failure. The subsequent upload/builds succeeded.

| Environment | Static RAM bytes | Application flash bytes | Result |
| --- | ---: | ---: | --- |
| serial_smoke | 21,472 | 269,061 | Passed |
| i2c_smoke | 21,800 | 285,849 | Passed |
| oled_smoke | 21,960 | 300,837 | Passed |

These are compiler size reports, separate from measured runtime heap. Final
logs are under ignored `.cache/verification/`:
`build-serial_smoke-final.log`, `build-i2c_smoke-final.log`,
`build-oled_smoke-network.log`, `probe-COM9.log`, and
`upload-serial_smoke-COM9-final.log`. Upload performed normal firmware-sector
replacement only; no full-flash erase, eFuse burn or security-setting change ran.

SHA-256 of produced binaries (not committed):

| Environment | Firmware SHA-256 |
| --- | --- |
| serial_smoke | `f3a1d1ddfed118563a2606c861c081965aac8c6c0ec8f23839186e3dff7db58e` |
| i2c_smoke | `f99f903f456b6c077e44d5187ad09b6ce27e413f53a597ab443ef19d4e40eb3a` |
| oled_smoke | `d7582f0cf0107b7711edee58807f182a20957a5779e5e32328be9557b254bccf` |

Capture-time file hashes are retained locally in
`.cache/verification/tested-file-hashes.json`, including `src/main.cpp`:
`9b437b4c2fb8c6e906863befaa627f1a30da6058b49bc93a470c0b21b8952828`.

### Ten-minute physical serial test — failed acceptance

- Power/wiring: USB only; OLED, servo, buzzer and RFID disconnected, as explicitly
  confirmed by the owner. Only `serial_smoke` was uploaded.
- Capture: COM9 at 115200; started 2026-12-14 23:58:23 IST, ended approximately
  2026-12-15 00:08:24 IST. The deliberate EN/RTS startup reset is excluded.
  A monotonic deadline measured 600.015 seconds after `[CORE] READY`.
- Startup observed: `BLACKWALL | Phase 1 smoke | 0.1.0`,
  `chip=ESP32-D0WD-V3 rev=3 cores=2 flash_bytes=4194304 reset=1`, and
  `[CORE] READY`. The Arduino API prints revision 3; the esptool query separately
  identified the full revision as 3.1.
- 600 runtime serial records arrived; 590 parsed as complete heartbeats, with
  valid device uptimes increasing from 1,000 to 600,000 ms. Ten records contain
  64 bytes of `0xff` replacing part of a heartbeat. Their cause is not established.
- Nine gaps between valid uptime records exceed 1.5 seconds: eight are 2,000 ms
  and one is 3,000 ms. Every gap contains one or two corrupted records. This
  prevents a clean heartbeat continuity pass; it does not establish a CPU stall.
- Consecutive runtime record arrival intervals, including damaged records, were
  984–1,016 ms. No host-only delivery delay over 1.5 seconds was observed.
- All valid samples reported free heap 350,492 bytes and minimum heap 345,124
  bytes, including the final five minutes. No valid uptime regression, later
  startup banner, watchdog, brownout or reboot message was observed. Damaged
  records limit what can be concluded; this is not an overall stability pass.
- The port was closed reliably. The helper returned exit code 1 for failed
  acceptance, not a Windows port access error. No port conflict was encountered.

Private evidence directory: `.cache/verification/serial-20261214-235823/`.
It contains `serial.raw`, `serial.txt`, `serial.jsonl`, the original `summary.json`,
and the exact `capture-tool-used.py` snapshot. `reviewed-analysis.json` explicitly
counts corruption and labels gaps as observed intervals between valid records;
it was generated offline after improving the analyzer. Original evidence hashes
were verified again, and the original summary was preserved.

- Raw serial SHA-256: `607465e07df3d6828ef1d32c9c87c290a25420efb06ef610282a5d328aed51b1`
- Original summary SHA-256: `5ef01a37670e3051585a0ef6c23be6a314023c8fd6ebeb081dbba3e2033a2dea`
- Capture tool used SHA-256: `15493117d5f3834915564c69e7e2c42f9264bf8b0fe77eaec2430d0d6fa9dd8a`

### Host capture verification

The helper's `Capture` action records raw bytes and timestamped lines at 115200,
uses a real monotonic deadline, finite read timeouts and reliable port cleanup,
and reports observed uptime intervals separately from host delivery delays and
serial corruption. Twelve synthetic
tests passed, including missing heartbeats, uptime regression/reset, host delay,
declining heap, missing startup/tail, short captures, silent-device deadline and
disconnect cleanup. Follow-up checks ensure corrupted extra lines cannot pass
and a reset sharing READY's host timestamp is not excluded. These are host
utility checks, not physical acceptance.
Evidence: `.cache/verification/capture-tests-final.log`.

## Initial scaffold — 2026-12-14

| Check | Evidence | Status |
| --- | --- | --- |
| Chip identity | Owner supplied successful esptool 4.11.0 output: ESP32-D0WD-V3, revision 3.1, dual core, 240 MHz, 40 MHz crystal | Confirmed on reference board |
| Flash capacity | Same query reported manufacturer c4/device 6016, 4 MB flash | Confirmed on reference board |
| USB adapter | CP210x, VID:PID 10C4:EA60; COM9 on owner's machine | Detected; port varies by machine |
| Initial source | Serial heartbeat, two-address I2C probe, optional OLED adapter | Prepared |
| Dependencies | Espressif32 7.0.1 / Arduino 2.0.17; SSD1306 2.5.13; GFX 1.11.11; BusIO 1.17.0 | Pinned |
| PowerShell helper syntax | Parsed without syntax errors | Passed; does not prove Setup/Build succeeds |
| CI compilation | All three environments compiled on Ubuntu in [run 1](https://github.com/Ayaan1911/Blackwall/actions/runs/49355366411) for commit `66eb619a471bdb729c21b272606fe40e65e12f6b` | Passed |
| Local Windows build | Owner supplied successful serial_smoke output; generated binary inspected in D: project folder | Passed for original local scaffold; local I2C/OLED results still pending |
| Firmware upload | No successful BLACKWALL upload confirmed | Pending |
| USB serial 10-minute soak | No heartbeat capture/bench result supplied | Pending |
| OLED identity/rendering | Controller, address, resolution and visible pixels not confirmed | Pending |
| Servo/buzzer/RC522 | Not initialized; electrical details not verified | Deferred |

The owner copied the scaffold to `D:\Projects\BLACKWALL` and completed the local
serial-only build. No hardware phase is complete from compilation alone.

## First successful compile

[Firmware commit 66eb619](https://github.com/Ayaan1911/Blackwall/commit/66eb619a471bdb729c21b272606fe40e65e12f6b)
passed [GitHub Actions run 1](https://github.com/Ayaan1911/Blackwall/actions/runs/49355366411).

| Environment | Build result | Static RAM bytes | Application flash bytes |
| --- | --- | ---: | ---: |
| serial_smoke | Passed | 21,472 | 269,093 |
| i2c_smoke | Passed | 21,800 | 285,929 |
| oled_smoke | Passed | 21,960 | 300,941 |

These are compiler size reports, not measured runtime free heap. No CI binaries
were flashed to the reference board. The docs-only evidence update does not
change the tested firmware.

## Successful Windows serial build

The owner supplied PlatformIO output showing `serial_smoke SUCCESS` from the
D: project folder. The produced binary was also inspected locally: 269,424 bytes.
The size report lists 21,472 bytes static RAM and 269,061 bytes application flash.

This is the original, not-yet-Git-synced local scaffold, whose banner still says
`BLACKWALL OS`. It is not attributed to the newer GitHub firmware commit.
Local I2C/OLED builds and physical runtime tests are not confirmed by this output.

- Firmware binary SHA-256: `6d1c02b040e3091df2ef380df16348ba8176ccf98ff5669c18720766a4d23fc0`
- Local `src/main.cpp` SHA-256: `663982a1dd42feeee24f325e5679510631fbf97c0f395730dabc744bf07bbaa0`

The earlier agent-side compiler launch error does not prevent compilation from
the owner's PowerShell. No upload/erase/serial soak is inferred from a build.

## Remaining acceptance gates

1. Verify the OLED's supported voltage, controller and resolution from a clear
   back-side photo or product specification. Front labels are recorded above.
2. With power disconnected, wire the verified compatible OLED; run `i2c_smoke`
   at only 0x3c/0x3d, then configure `oled_smoke` to match the verified module.
3. Have the owner confirm readable BLACKWALL/uptime/heap pixels physically.
4. Power down, disconnect OLED and reboot the matching OLED firmware; confirm
   a display error and continuing serial heartbeat before completing Phase 1.

For each phase, add commit, hardware/power/wiring, acceptance checks and actual
result. Label simulated, unverified or deferred results. CI alone cannot complete
a physical acceptance gate.
