# Implementable roadmap

## Operating contract

- CORE owns module lifecycles, bounded scheduling, configuration and logs.
- SPECTRE observes authorized Wi-Fi/BLE metadata in explicit, bounded sessions.
- SENTINEL explains baseline deviations; a score is evidence of change, not proof of attack.
- GHOST serves harmless decoys only on an explicitly isolated lab network.
- AEGIS signs narrowly scoped approvals; an RFID UID is an identifier, never a secret.
- NEXUS displays read-only telemetry. It cannot run laptop commands or approve requests.

Keep modules disabled until their phase passes. Start with a cooperative `millis()`
scheduler over Arduino's existing FreeRTOS runtime. Add tasks only when measured
latency requires them. Avoid a React/backend/database stack until it solves a
demonstrated need. Reuse small reviewed drivers, not complete firmware images.
Classic ESP32 has 2.4 GHz Wi-Fi and a shared Wi-Fi/Bluetooth radio; do not assume
5 GHz, PSRAM, concurrent uninterrupted scans, or full packet visibility.

## Phase 0 — toolchain, provenance and board identification

1. Recover prior context and inspect hardware photograph without treating labels as measurements.
2. Inventory drive space, Python, PlatformIO, installed ESP32 platform/core and serial ports.
3. Pin a classic `esp32dev` build and audit licenses/API compatibility before selecting dependencies.
4. Put the project, Python environment, packages and temporary files on D:.
5. With only USB connected, read chip ID and flash ID through an identified USB serial port.
6. Preserve optional existing flash backup privately; never touch eFuses.

Acceptance: exact chip family/revision, flash bytes and COM port recorded; D: setup
works; all three smoke builds compile; notices and source references accompany
every integrated external component. A detected CP210x adapter alone does not
identify the ESP32 silicon. No hardware gate passes from a compile alone.

## Phase 1 — CORE and OLED smoke tests

1. Upload `serial_smoke`; inspect reset reason, flash size and one-second heartbeat.
2. Run 10 minutes USB-only; record min/free heap, resets and serial timestamps.
3. Power down. Verify OLED pin labels, supply, controller and resolution; wire only OLED.
4. Run `i2c_smoke`: probe just 0x3c/0x3d. Investigate errors before display commands.
5. Run `oled_smoke` with matching controller/address/geometry; confirm readable text.
6. Unplug power, remove OLED, reboot: serial must continue when the display is absent.

Acceptance: 10 minutes without watchdog/brownout/reboot or unexplained heartbeat
gaps over 1.5 seconds; heap stable after startup; readable BLACKWALL/uptime/heap;
missing OLED produces an error and continuing heartbeat. Compile-time scheduler
checks include deadlines and `millis()` rollover. Record physical observations.

## Phase 2 — SPECTRE metadata discovery

1. Define authorized lab scope: allowed channels, duration, BSSIDs/BLE test devices,
   local retention and an explicit start/stop mechanism. Radio stays off at boot.
2. Implement passive Wi-Fi discovery using the pinned core's actual passive flag;
   do not copy an API call labelled passive without checking defaults.
3. Retain bounded records for authorized devices: BSSID, RSSI, channel, advertised
   auth mode, timestamp; discard unrelated observations. No payload/credential capture.
4. Select and compile a compatible NimBLE version; implement passive advertisement
   discovery with active scan requests and connections disabled.
5. Schedule Wi-Fi and BLE windows separately; free SDK scan results after each window.

Acceptance: only requested scope is retained, no automatic association/probing or
BLE connections, stop completes within the defined window, bounded counts and
overflow are observable; one hour without reset or progressive heap loss. Verify
radio behavior with lab observations, not just comments in source. No broad IP,
port, hidden-network enumeration, deauthentication, injection or impersonation.

## Phase 3 — SENTINEL baseline and explainable anomalies

1. Define a versioned feature schema from Phase 2 observations: per-device median
   RSSI/change, seen/missing ratio, channel/auth changes and observation counts.
2. Gather known-normal lab sessions; record missing observations and scan-window duration.
3. Implement bounded rolling statistics and an explainable 0–100 deviation score,
   with warmup, hysteresis and recovery. Duplicate SSIDs alone are not an attack.
4. Replay synthetic fixtures for normal change, one configured anomaly, missing data
   and legitimate multi-AP networks. Keep physical alarms disabled initially.

Acceptance: deterministic replay; warmup cannot emit a confident alarm; missing
data is distinguished from zero; each score lists reasons; measure false alerts
on a separate normal session. No fabricated security/accuracy percentage.

## Phase 4 — NEXUS read-only telemetry

1. Stabilize a bounded telemetry/event schema over USB serial first.
2. Display health, active module, scan timestamps, baseline state and event reasons
   in a minimal laptop view. Synthetic data is visibly labelled.
3. If an ESP32 web dashboard is useful, expose authenticated GET telemetry only on
   an authorized local network; make every data route read-only. No default passwords,
   external assets/CDNs, remote shell, control endpoints or embedded GitHub token.
4. Escape all SSID/device strings; rate-limit clients and cap response sizes.

Acceptance: missing/stale device data is clear; malformed metadata cannot inject
HTML; unauthorized requests fail; GET never initiates scanning/configuration;
unknown write methods/routes fail; reconnect recovers; browser load stays bounded.

## Phase 5 — GHOST isolated lab decoy

1. Explicitly select isolated lab mode; do not bridge to home/work/public networks.
2. Start with one fixed banner service, not an interactive shell or login page.
3. Log only connection time, lab peer identifier and event category. Discard received
   payload without storage. No username/password prompts or raw client-input logs.
4. Cap concurrent clients, bytes consumed, idle time and event storage; test using
   a specific known lab client. Disable conflicting scan/server modes as needed.

Acceptance: no WAN exposure/forwarding, no credential fields/payload retention;
connection/idle/size limits hold; slow clients do not block CORE; boot returns
to the safe disabled state; GHOST can be stopped without resetting the device.

## Phase 6 — AEGIS signed authorization and RFID presence

1. Adapt only the attendance project's MFRC522 hardware access; remove attendance
   dependencies/UID authorization and add timeout, halt/crypto cleanup and debounce.
2. Read a compatible 13.56 MHz key fob as a local presence hint. Confirm its type;
   the lost white card is unnecessary only if this fob is compatible.
3. Specify canonical approval messages binding device ID, random nonce, action,
   target digest, session, expiry and policy version; provision a device key and
   pin its public key at the verifier. No approval path in read-only NEXUS.
4. Show the exact action on the OLED and require a separate deliberate local
   gesture. Verify a suitable touch input; do not treat a fob tap as proof of identity.
5. Implement audited crypto with the pinned ESP32 SDK, bounded parsing, expiry,
   one-use challenges and reboot-safe replay rejection. Default to deny.

Acceptance: changed action/target, wrong key/device/session, expired/replayed
challenge, malformed input, repeated fob UID and reboot replay are rejected.
Only an explicitly confirmed valid request verifies. Classic ESP32 without a
secure element is a prototype; document physical key-extraction limitations.

## Phase 7 — physical indicators after power verification

1. Identify buzzer module voltage/input/current needs and safe drive circuit.
2. Verify SG90 supply voltage and available peak current; keep it off ESP32 3V3.
   Use an adequate separate regulated supply with common ground when available;
   no servo test until the power plan is verified.
3. Audit GPIO/LEDC conflicts, reserve safe pins, limit servo travel and rate,
   default to neutral/off and implement alarm cooldown/mute.

Acceptance: no reset or supply sag during repeated unloaded movement; no mechanical
stall; alarms recover/mute; disconnected actuator cannot crash CORE. If available
parts cannot provide verified safe power/drive, defer that actuator rather than
claim the no-purchase build can safely drive it.

## Phase 8 — on-device ML and final qualification

1. Review the user's ML repository separately; reuse methodology only until data,
   licenses and feature availability are verified. Flow/packet IDS features cannot
   be substituted for beacon/advertisement features.
2. Collect labelled authorized sessions with the Phase 3 feature schema; split by
   session/time/device to prevent leakage. Keep a simple heuristic baseline.
3. Select/pin emlearn and a small supported model; train off-device and compile
   generated inference code for classic ESP32. Record schema/version with model.
4. Compare host and device predictions, latency, flash, min heap, precision/recall
   and false-positive rate; reject a model that adds no measured value.
5. Add versioned NVS config with validated lengths/ranges, atomic update/recovery,
   bounded flash log rotation and explicit retention. Never log secrets.
6. Run a 24-hour scheduled-mode soak, power-loss recovery, resource limits and
   clean-machine D: rebuild. Review complete redistribution notices before release.

Acceptance: held-out metrics reported with sample counts; host/device parity on
golden vectors; <20 ms inference target measured on the board; at least 50 KB
minimum free heap target during the worst approved mode (adjust only with evidence);
no unexplained resets/log growth; configuration recovers after interrupted writes;
document module incompatibilities, firmware hash, pins and exact dependency versions.

## Order and stop conditions

Complete Phases 0/1 before radio or actuator work. Phase 3 depends on Phase 2;
Phase 4 uses the stable telemetry schema; GHOST and AEGIS can be added one at a time
after CORE remains responsive. Every dependency upgrade reopens its compatibility
and license check. Schedule effort after physical verification rather than promise
an unmeasured one-day integration.
