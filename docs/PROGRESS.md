# BLACKWALL progress and next action

Evidence source: [STATUS](STATUS.md). This concise file is for resuming work without rereading the entire chat or raw logs.

| Area | State | Evidence/limit |
| --- | --- | --- |
| Classic ESP32 / 4 MB | Hardware verified | Owner esptool and local probe |
| CORE serial heartbeat | Hardware tested | Clean 600-second USB-only retest; earlier corrupted run retained, cause unknown |
| OLED I2C and display | Hardware tested for this module | 0x3c ACK; owner saw readable updating text; missing display did not stop serial |
| OLED exact controller/resolution/manufacturer rating | Unknown | Compatible 3.3 V bench trial does not identify part |
| SPECTRE | Compiled; board test pending | Explicit BSSID/channel passive session, three 120 ms windows, one retained target observation per window; runtime limits unmeasured |
| SENTINEL / NEXUS | Planned | No anomaly decisions or dashboard yet |
| PHANTOM / TRACE / WATCHTOWER / CHAOS / GHOST / AEGIS | Planned | No implementation yet |
| Local Git | `7b22c88` fetched and fast-forwarded before this increment | Working checkpoint to be recorded in STATUS |

The handoff calls the product BLACKWALL OS, but the project name remains BLACKWALL. Earlier Phase 0/1 smoke work is preserved as verified groundwork; the revised roadmap calls the next engineering increment CORE stabilization, followed by SPECTRE. Do not erase or relabel the past bench results.

Next physical gate: owner supplies an authorized broadcast SSID, exact BSSID and
2.4 GHz channel plus wiring confirmation. Then upload `spectre_smoke`, send
`SCOPE BSSID CHANNEL SSID` and `START` over serial, capture the bounded three
passive windows, and verify radio stop, OLED summary, free/minimum heap and
target-only output. No ambient device identifiers or raw logs go into Git.

For efficient VS Code work: read this file, relevant source and only the referenced sections of ROADMAP/STATUS. Reuse the existing D: toolchain and tests. Avoid replaying completed checks or copying large logs into chat.
