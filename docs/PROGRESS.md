# BLACKWALL progress and next action

Evidence source: [STATUS](STATUS.md). This concise file is for resuming work without rereading the entire chat or raw logs.

| Area | State | Evidence/limit |
| --- | --- | --- |
| Classic ESP32 / 4 MB | Hardware verified | Owner esptool and local probe |
| CORE serial heartbeat | Hardware tested | Clean 600-second USB-only retest; earlier corrupted run retained, cause unknown |
| OLED I2C and display | Hardware tested for this module | 0x3c ACK; owner saw readable updating text; missing display did not stop serial |
| OLED exact controller/resolution/manufacturer rating | Unknown | Compatible 3.3 V bench trial does not identify part |
| SPECTRE | Scoped scans, OLED, STOP and phone hotspot on/off/on hardware tested | Hotspot present 3/3, then not seen 3/3, then new-BSSID reappearance 3/3; no missing-device event. Router channel-change gate pending. |
| SENTINEL / NEXUS | First alert label, OLED alert view and live NEXUS follower board-tested | Older scoped phone identity not seen in 3/3 adequate windows; latest alert showed 3/4 events on serial and OLED. Same-boot suppression remains unverified after a private helper closed the port early. Serial damage remains intermittent. |
| PHANTOM / TRACE / WATCHTOWER / CHAOS / GHOST / AEGIS | Planned | No implementation yet |
| Local Git | `e034541` was the starting checkpoint | Completed evidence preserved; private captures ignored |

One corrected bounded phone-hotspot-off session on the stored older identity
raised `known_ap_not_seen`: 3/3 adequate windows, 360 ms coverage, zero scan
errors, radio off, and 3/4 events. The owner confirmed the new OLED alert and
3/4 count are readable and unclipped. An ignored helper error closed the
serial connection after the first `EVENTS` snapshot, so the second in-boot
session and suppression OLED label remain unverified. A separate rejected
scope from a truncated private SSID sent no START; its two damaged post-READY
lines remain private evidence. See latest STATUS. No baseline was cleared.

The new OLED layout was uploaded and checked with the owner, without a radio
session. The board restored a baseline and 2/4 events; a complete serial
`EVENTS` reply agreed. The owner saw readable `History only`, `Events 2/4`,
idle scan counts, coverage/errors and increasing uptime with no clipping or
shift. This verifies the restored-history view, not the new alert or
suppression labels on hardware. The short private serial capture was clean;
older intermittent pre-READY damage remains unresolved. See latest STATUS.

The new SENTINEL OLED view has compact result and retained-ring count rows,
alongside SPECTRE windows, seen count, coverage, errors and uptime. Normal
presence, sampled scoped absence, scan failure, poor coverage, STOP and
suppression have distinct labels; restored history is marked as history.
Static synthetic assertions and all four firmware builds passed. The
restored-history and first-alert layouts have since been uploaded and visually
checked; the suppression layout remains pending. See STATUS and
[SENTINEL](SENTINEL.md).

Offline startup investigation: the latest private raw capture has 2,370
damaged pre-READY lines and zero damaged post-READY lines. Raw bytes and
decoded JSONL match line for line; two earlier repeated bursts match the
preceding capture's trailing fragment. The source of those bytes remains
unknown. A Windows host-clock defect was demonstrated and corrected in both
capture helpers: future host read timestamps use `perf_counter()` instead of
15.625 ms `monotonic()` ticks. The fix does not change raw capture or claim
startup repair. Eleven `tests` host tests and 12 serial-capture tests passed;
see the latest STATUS entry. No board action is needed for this checkpoint.

The handoff calls the product BLACKWALL OS, but the project name remains BLACKWALL. Earlier Phase 0/1 smoke work is preserved as verified groundwork; the revised roadmap calls the next engineering increment CORE stabilization, followed by SPECTRE. Do not erase or relabel the past bench results.

The owner's router admin credentials and manual channel controls are unavailable.
Its physical channel-change gate remains pending; do not request credentials,
reset the router or label the hotspot on/off/on test as channel-change success.
NEXUS now imports a private `EVENTS` capture for a read-only local timeline and
redacted exports; see [NEXUS](NEXUS.md). The off capture had repeated partial
startup lines before READY; its completed session and event after READY were
intact. Preserve that raw evidence and investigate the serial path before
claiming startup cleanliness. The physical router channel-change gate remains
pending. No ambient identifiers or raw logs go into Git.

SENTINEL now stores the baseline and four-event ring in one versioned NVS blob.
Read [SENTINEL](SENTINEL.md) before changing a baseline: a different `SCOPE`
is rejected until explicit `CLEAR STORED`. Saves run only from the idle loop
after a baseline change or event. Build and reboot verification are recorded
in STATUS; the earlier pre-READY serial repetition and physical router channel
change gate remain open.

Alert policy now labels normal presence as evidence, STOP as operational, and
adequate absence/scan-health conditions as alerts. Repeated same-reason alerts
inside five minutes leave the four-event ring unchanged and print a suppression
explanation. Cooldown resets on reboot; the NVS record stays at version 1.

NEXUS `--follow` now refreshes the local timeline from complete `EVENTS`
snapshots in an ignored capture file; partial or damaged input leaves the last
valid view intact. It never owns the serial port. A separate operator-run
`spectre_session.py --events` capture supplies the data. It is now host-tested
and has one bounded board capture; see [NEXUS](NEXUS.md) for the operator workflow.

One bounded owned-phone board capture has now verified the first
`known_ap_not_seen` alert label and a complete, redacted NEXUS follower update.
The OLED matched windows, seen count, coverage, errors and channel but does not
display the alert reason or event count. The phone rotated BSSID, so the stored
baseline was retained and cooldown suppression was not board-tested. The raw
capture remains ignored; see STATUS for pre-READY damage and exact metrics.

For efficient VS Code work: read this file, relevant source and only the referenced sections of ROADMAP/STATUS. Reuse the existing D: toolchain and tests. Avoid replaying completed checks or copying large logs into chat.
