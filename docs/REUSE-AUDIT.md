# Reuse and compatibility audit — 2026-12-14

Evidence levels matter: repository metadata or a README claim is not a successful
classic ESP32 compile. A compile is not a hardware test. Re-audit exact versions
before adding any deferred component. This is a targeted integration review,
not a security audit of every file in each upstream project.

## Integrated in this milestone

| Source | Version/reference | License checked | Decision and compatibility evidence |
| --- | --- | --- | --- |
| [Attendance firmware](https://github.com/Ayaan1911/ESP32-RFID-Attendance-System/tree/2fe4979f2b81aed5f79a59f1696ced9ac93b47f9/firmware/attendance_system) | `2fe4979f2b81aed5f79a59f1696ced9ac93b47f9` | Root MIT text, copyright 2026 Ayaan | Adapt small display code only; original `esp32dev` PlatformIO target matches provisional chip family. Build results are recorded separately in STATUS. |
| [Adafruit SSD1306](https://github.com/adafruit/Adafruit_SSD1306/tree/2.5.13) | 2.5.13 | `license.txt`: BSD with non-endorsement clause | OLED build only. Arduino `architectures=*` is not enough by itself; compile exact version and confirm physical controller/geometry. |
| [Adafruit GFX](https://github.com/adafruit/Adafruit-GFX-Library/tree/1.11.11) | 1.11.11 | `license.txt`: BSD, two listed conditions | Required by SSD1306; pinned instead of accepting a moving transitive version. |
| [Adafruit BusIO](https://github.com/adafruit/Adafruit_BusIO/tree/1.17.0) | 1.17.0 | `LICENSE`: MIT | Required by GFX; pinned explicitly. |
| [PlatformIO Espressif32](https://github.com/platformio/platform-espressif32) | 7.0.1 installed | `platform.json`: Apache-2.0 metadata | Tooling, classic Xtensa ESP32 board profile; no new global installation. |
| [Arduino ESP32](https://github.com/espressif/arduino-esp32/tree/2.0.17) | 2.0.17; package `3.20017.241212+sha.dcc1105b` | Package metadata LGPL-2.1-or-later | Existing core; do not confuse package 3.20017 with Arduino core 3.x. Distribution of linked binaries needs a complete component/SDK notice and relinking/source review. |

Exact upstream license texts for copied display code and selected Adafruit libraries
are retained under `LICENSES/`. Downloaded libraries remain external dependencies;
the deliverable contains source and notices, not redistributable SDK binaries.

## Attendance driver findings

Inspected pinned `platformio.ini`, display manager, RFID service, storage manager,
Wi-Fi manager and their display/RFID headers. No changes were sent to GitHub.

- Display: 128x64, 0x3c, Adafruit SSD1306. Original `initOLED()` loops forever on
  allocation/init failure; BLACKWALL probes for ACK and returns to serial on failure.
  `begin()` success alone does not confirm that a physical display rendered.
- RFID: MFRC522 over SPI, CS5/RST4. `processRFID()` calls the attendance controller;
  extract hardware access only in Phase 6. Missing reader halts the original;
  BLACKWALL must return a module error instead. Add end-of-card halt/crypto cleanup
  and debounce before reuse. UID formatting/lookup is not authorization.
- Storage: `loadUsers()` trusts persisted `userCount` and has no array-capacity
  parameter; reject copying it into CORE. Validate schema/count/length and NVS
  operation results in a separate small configuration implementation later.
- Wi-Fi: 12-second blocking connection loop plus display delays, and a credentials
  header fallback. Not imported: Phase 1 must be offline and responsive.
- PlatformIO dependencies were unpinned upstream. BLACKWALL pins the selected
  display stack and leaves MFRC522 out until the RFID phase is tested.

## Previously suggested upstream projects — no code imported

| Candidate | Evidence inspected | Decision |
| --- | --- | --- |
| [NetGuard Pro](https://github.com/nithyaganesh77/netguard-pro/tree/d12164e569153b0fb7cb11e467f71882be959848) | Root MIT text, `platformio.ini`, `config.h`, scanner source/header and README | Classic `esp32dev` target is real; no build performed here. Source calls `WiFi.scanNetworks(false, true)` with default passive=false, despite a passive/receive-only description. It blocks, has no authorization filter, marks duplicate SSIDs as possible rogue, enables AP+STA, and config supplies default AP credentials. Its dependency list also includes BLE Keyboard. Do not import wholesale or run its firmware. Use core SDK APIs for a scoped passive scanner in Phase 2. |
| [Bruce](https://github.com/BruceDevices/firmware) | Repository license metadata; derivative README | AGPL-3.0; not selected. No source integration/security/compile review performed. Hardware-specific and offensive functionality is outside this project. |
| [BRUCER-LITE](https://github.com/neryjah-del/BRUCER-LITE-ESP32DOIT) | README and AGPL-3.0 metadata | Explicit classic ESP32-D0WD-V3/4 MB/SSD1306 profile, but requires extra menu buttons and declares a prerelease. Upstream bench claim is not our test. No code imported. |
| [NanoC6 honeypot](https://github.com/7h30th3r0n3/NanoC6-ESP32-Honeypot) | README; repository metadata has no declared license | README claims other ESP32 support, including Atom Lite, so C6 name alone does not prove incompatibility. It explicitly logs all client input and simulates a shell. License is unverified; classic build not tested. Reject source integration and raw-input logging. Implement one tiny fixed-banner lab service later. |
| [NimBLE-Arduino](https://github.com/h2zero/NimBLE-Arduino) | README lists ESP32 and 2.x migration; Apache-2.0 metadata | Strong BLE candidate, not yet cleared for a specific version/core pair. Review full license/NOTICE, pin release and compile passive scan example before integration; do not copy old callbacks across major versions. |
| [emlearn](https://github.com/emlearn/emlearn) | README: MIT, C99 inference, ESP32 among tested platforms; MIT metadata | Deferred. Audit exact inference headers/generated model and version; compile for classic Xtensa. Existing flow-based IDS models cannot be assumed compatible with observable wireless metadata. |
| [ESP-DASH](https://github.com/ayushsharma82/ESP-DASH) | README and GPL-3.0 metadata | GPLv3 OSS version, separately licensed Pro. Not selected for the minimal read-only view; no source or compile review performed. |
| [ESP32Servo](https://github.com/madhephaestus/ESP32Servo) | README contains LGPL-2.1-or-later notice and states Arduino ESP32 v3.0.0+ | Current source cannot be assumed compatible with the installed 2.0.17 core. Deferred until power is verified; choose/review a compatible release or SDK PWM instead of upgrading the entire core just for this. |
| [MFRC522](https://github.com/miguelbalboa/rfid) | Used by attendance firmware; repository metadata says Unlicense | Not included yet. Pin/review actual release, full license and classic ESP32 SPI example in Phase 6. The RC522/fob combination does not provide cryptographic identity. |

Metadata-only license observations above are screening results, not clearance to
copy. Deferred dependencies need exact source, complete notices and build review
when the relevant phase begins. The two other user repositories mentioned in the
old conversation were not inspected in this milestone.

## Authoritative configuration references

- [PlatformIO esp32dev profile](https://docs.platformio.org/en/latest/boards/espressif32/esp32dev.html): generic classic ESP32 target with provisional 4 MB flash.
- [PlatformIO environment variables](https://docs.platformio.org/en/latest/envvars.html): project-local package/build/cache paths.
- [Espressif esptool commands](https://docs.espressif.com/projects/esptool/en/latest/esp32/esptool/basic-commands.html): non-writing identification and optional flash backup. Local v4.11 command names use underscores.

Runtime limits and safe behavior are verified through the acceptance gates in
ROADMAP, not inherited from upstream marketing or earlier chat estimates.
