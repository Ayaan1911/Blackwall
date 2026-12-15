# BLACKWALL roadmap (revised 15 Dec 2026)

Read [PRODUCT_SPEC](PRODUCT_SPEC.md) for user behavior, [PROGRESS](PROGRESS.md) for current state, [STATUS](STATUS.md) for test evidence and [THIRD_PARTY_AUDIT](THIRD_PARTY_AUDIT.md) before adding dependencies. Earlier Phase 0/1 smoke evidence retains its original labels; this roadmap renumbers future engineering increments without claiming new features are implemented.

## Critical path: first useful product

| Phase | Smallest deliverable | Acceptance gate |
| --- | --- | --- |
| 0. Preserve verified groundwork | Reconcile clean Git history, pinned classic ESP32 build, board identity, 600-second serial pass, OLED/absent-display pass and unknown OLED part details. Record boot/heap/flash metrics. | Existing smoke builds and bench behavior remain reproducible; past evidence preserved. Most checks already exist. |
| 1. CORE stabilization | Minimal module/mode interface, bounded event queue and log ring, validated NVS settings, nonblocking OLED/serial health, explicit radio schedule. | Queue overload bounded; settings survive reboot; headless boot and serial heartbeat pass; no progressive heap loss. Add abstractions only as needed for Phase 2. |
| 2. SPECTRE MVP | Passive, scheduled 2.4 GHz scans in an explicitly authorized scope; capped SSID/BSSID/channel/RSSI/auth metadata, scan duration/coverage/errors, OLED summary and serial samples. | Owner's AP detected across repeated windows; controlled channel change appears; no association/probe transmission by default; bounded heap and scan results; stop works. No ambient identifiers committed. |
| 3. SENTINEL + NEXUS MVP | Versioned known-AP baseline, explained rules with cooldown and coverage; read-only local timeline and redacted JSON/CSV export. | Controlled change yields exact reason, no-change control remains quiet, history survives reboot as designed, OLED/dashboard agree, unauthorized routes fail and output is escaped. |

Do not delay the first end-to-end demo for optional modes. An alert describes observed change, never proves an attack. Start with deterministic rules; ML waits for measured benefit.

## Expansion after the MVP

| Phase | Deliverable | Acceptance gate |
| --- | --- | --- |
| 4. PHANTOM | Passive BLE advertisements for configured test peripherals; shared Wi-Fi/BLE scan windows and coverage records. | Own BLE device appears/disappears as expected; Wi-Fi cadence and min heap remain within measured limits; no identity promise from randomized addresses. |
| 5. TRACE + WATCHTOWER | Rate-limited checks of explicit owned endpoints; bounded aggregate lab management-frame counters and channel/time coverage. | Owned service down/up and lab router reboot produce interpretable metrics; no broad IP/port scan, packet content or credentials stored. |
| 6. CHAOS | Desktop test-service fault injection or synthetic playback with start/stop, duration cap and rollback. | Latency/unreachability scenarios reproduce and recover; TRACE/SENTINEL record detection and recovery; no RF disruption. |
| 7. GHOST | One harmless fixed-banner decoy service in explicit isolated lab mode, bounded connection metadata. | Controlled laptop request is logged without collecting content/credentials; client/time/byte limits hold; monitoring mode recovers after exit. |
| 8. AEGIS + optional indicators | Paired verifier for nonce/action/target/expiry-bound signatures and deliberate local confirmation. Buzzer/servo only after voltage/current/GPIO checks. | Replay, expiry, mismatch and UID-only attempts fail; valid locally confirmed request verifies; indicator operation causes no brownout. |
| 9. Evaluation/release | Session-split dataset from actual observable features; compare rules with optional small ML model; soak, resource/security/license review. | Report sample counts, false positives, latency, RAM/flash and host/device parity; justify ML or rule-only release; document blind spots. |

## Implementation rules

- Classic ESP32: 2.4 GHz Wi-Fi only, shared Wi-Fi/BLE radio, no guaranteed simultaneous monitoring. Record sampled channel and duration; zero observations with poor coverage do not mean absence. [Espressif coexistence guide](https://docs.espressif.com/projects/esp-idf/en/v5.1.1/esp32/api-guides/coexist.html).
- Use the pinned Arduino ESP32 2.0.17 API's explicit passive Wi-Fi scan flag. The default is active; verify in the installed header before coding. [Arduino Wi-Fi API](https://docs.espressif.com/projects/arduino-esp32/en/latest/api/wifi.html).
- Scope radio and network tests to explicitly authorized devices/targets. No RF jamming, deauthentication, BLE disruption, packet flooding, credential capture or unbounded scans. CHAOS uses owned software services.
- Keep observations and event buffers capped; redact identifiers in shared exports; no secrets in Git/logs. A separate mode must release radio resources before another starts.
- Every phase records planned/implemented/compiled/hardware-tested/benchmarked distinctly in STATUS. Run relevant tests once per change; repeat only to resolve a new failure or required gate.
- Preserve the existing src/include/PlatformIO layout. Reorganize into firmware/ or hardware/ only when an actual build/wiring need justifies the migration.
