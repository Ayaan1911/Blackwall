# Changelog

## Unreleased

- Added a compile-gated `spectre_smoke` checkpoint: explicit serial scope and
  start/stop commands, three BSSID/channel-filtered passive Wi-Fi windows,
  bounded target observations, serial resource/coverage details and OLED
  summary. Router scope and physical radio testing remain pending.
- Uploaded `i2c_smoke` on the power-off verified 3.3 V OLED wiring; 0x3c
  acknowledged and 0x3d did not. Rebuilt/uploaded the provisional pinned
  SSD1306 128x64 test at 0x3c; serial reported commands sent and 20 clean
  heartbeats. The owner confirmed readable, unclipped BLACKWALL/uptime/heap
  pixels with updating uptime. After power-off OLED removal, the same firmware
  reported no ACK and continued 20 clean serial heartbeats. Exact controller,
  geometry and manufacturer voltage rating remain unidentified; no phase tag.
- Reviewed OLED/ESP32 photographs and recorded the provisional 3.3 V I2C
  wiring plan. Rebuilt `i2c_smoke` for the bench probe; hardware tests await
  power-off wiring confirmation. Controller and geometry remain unverified.
- Retested the USB-only serial firmware after the owner reseated the cable into
  the laptop: a full 600.016-second run passed with 600 complete heartbeats,
  zero runtime corruption or resets, exact 1,000 ms device uptime steps, and
  constant free/minimum heap. The earlier failed raw capture remains preserved;
  its cause is unconfirmed. Recorded OLED front pin labels, with electrical and
  display identity still pending.
- Verified all three Windows smoke builds and USB-only `serial_smoke` upload on
  the freshly detected COM9 CP210x; repeated chip/4 MB flash identification.
  The full ten-minute capture failed serial continuity acceptance: 10 corrupted
  records left nine 2–3 second gaps between valid heartbeats. Heap stayed constant;
  no reset/watchdog/brownout was observed. Cause remains unconfirmed; OLED tests
  remain pending, and no phase-complete tag was created. See STATUS for evidence.
- Added bounded serial capture with raw/timestamped private evidence, a monotonic
  ten-minute deadline, finite reads, cleanup and separate host/device gap analysis.
- Added twelve synthetic capture/analyzer checks to local validation and CI.
- Corrected the pinned helper's upgrade-check interval: zero triggered a network
  check after every command rather than disabling checks.
- Added classic ESP32 Phase 0/1 scaffold: serial heartbeat, targeted I2C probe
  and optional SSD1306 display test.
- Added pinned dependencies, upstream notices and a targeted reuse audit.
- Added phased roadmap, bench guide, hardware gates and verification ledger.
- Added Windows project-local tool helper and GitHub compile workflow.
- Verified all three smoke environments compile in GitHub Actions run 1 for
  firmware commit `66eb619a471bdb729c21b272606fe40e65e12f6b`; hardware tests remain pending.

Hardware identity/4 MB flash were confirmed from owner-run esptool output.
Compile, upload and bench results are separate; no phase-complete release is declared.
