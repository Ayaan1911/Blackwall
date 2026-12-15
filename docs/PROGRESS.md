# BLACKWALL progress and next action

Evidence source: [STATUS](STATUS.md). This concise file is for resuming work without rereading the entire chat or raw logs.

| Area | State | Evidence/limit |
| --- | --- | --- |
| Classic ESP32 / 4 MB | Hardware verified | Owner esptool and local probe |
| CORE serial heartbeat | Hardware tested | Clean 600-second USB-only retest; earlier corrupted run retained, cause unknown |
| OLED I2C and display | Hardware tested for this module | 0x3c ACK; owner saw readable updating text; missing display did not stop serial |
| OLED exact controller/resolution/manufacturer rating | Unknown | Compatible 3.3 V bench trial does not identify part |
| SPECTRE / SENTINEL / NEXUS | Planned | No wireless monitoring or dashboard yet |
| PHANTOM / TRACE / WATCHTOWER / CHAOS / GHOST / AEGIS | Planned | No implementation yet |
| Local Git | Clean at handoff | Latest observed head 417e312 before this planning update |

The handoff calls the product BLACKWALL OS, but the project name remains BLACKWALL. Earlier Phase 0/1 smoke work is preserved as verified groundwork; the revised roadmap calls the next engineering increment CORE stabilization, followed by SPECTRE. Do not erase or relabel the past bench results.

Next coding milestone: add the smallest bounded SPECTRE scan behind explicit authorized configuration, using the installed Arduino ESP32 2.0.17 API's passive flag. Report scan duration, channel coverage, free/minimum heap, errors and capped observation count on serial and OLED. Do not associate to an AP or transmit probe requests by default. Compile, test on the owner's board, update STATUS with actual results, then commit. Confirm observation scope and physical wiring before any radio run; no scan results or device identifiers go into Git.

For efficient VS Code work: read this file, relevant source and only the referenced sections of ROADMAP/STATUS. Reuse the existing D: toolchain and tests. Avoid replaying completed checks or copying large logs into chat.
