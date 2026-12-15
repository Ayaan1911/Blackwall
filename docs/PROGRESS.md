# BLACKWALL progress and next action

Evidence source: [STATUS](STATUS.md). This concise file is for resuming work without rereading the entire chat or raw logs.

| Area | State | Evidence/limit |
| --- | --- | --- |
| Classic ESP32 / 4 MB | Hardware verified | Owner esptool and local probe |
| CORE serial heartbeat | Hardware tested | Clean 600-second USB-only retest; earlier corrupted run retained, cause unknown |
| OLED I2C and display | Hardware tested for this module | 0x3c ACK; owner saw readable updating text; missing display did not stop serial |
| OLED exact controller/resolution/manufacturer rating | Unknown | Compatible 3.3 V bench trial does not identify part |
| SPECTRE | Scoped scans, OLED, STOP and phone hotspot on/off/on hardware tested | Hotspot present 3/3, then not seen 3/3, then new-BSSID reappearance 3/3; no missing-device event. Router channel-change gate pending. |
| SENTINEL / NEXUS | Bounded version 1 baseline and four-event ring built; NEXUS planned | Synthetic decisions and firmware compile pass. Board presence and adequate-coverage not-seen events were emitted and retrieved; pre-READY serial repetition remains unexplained. |
| PHANTOM / TRACE / WATCHTOWER / CHAOS / GHOST / AEGIS | Planned | No implementation yet |
| Local Git | `dcfa80d` was the starting checkpoint | Completed evidence preserved; private captures ignored |

The handoff calls the product BLACKWALL OS, but the project name remains BLACKWALL. Earlier Phase 0/1 smoke work is preserved as verified groundwork; the revised roadmap calls the next engineering increment CORE stabilization, followed by SPECTRE. Do not erase or relabel the past bench results.

The owner's router admin credentials and manual channel controls are unavailable.
Its physical channel-change gate remains pending; do not request credentials,
reset the router or label the hotspot on/off/on test as channel-change success.
The new SENTINEL presence and adequate-coverage not-seen events were observed
on board. The off capture had repeated partial startup lines before READY;
the completed session and event after READY were intact. Preserve that raw
evidence and investigate the serial path before claiming startup cleanliness.
No ambient identifiers or raw logs go into Git.

For efficient VS Code work: read this file, relevant source and only the referenced sections of ROADMAP/STATUS. Reuse the existing D: toolchain and tests. Avoid replaying completed checks or copying large logs into chat.
