# Verification status

## SENTINEL first-alert OLED check; suppression pending — 2026-12-16 (IST)

The owner confirmed USB, tested OLED wiring, disconnected servo/buzzer/RFID,
and the phone hotspot off. Firmware from the previous checkpoint remained on
the board; no upload, NVS clear, baseline replacement or router change was
performed. Private stored-event evidence supplied the older baseline's exact
SSID, BSSID and confirmed channel 6. No identifiers or raw captures entered
Git.

An ignored one-off helper's first `SCOPE` was rejected as
`baseline_identity_locked_clear_required` because its private parser cut an
SSID containing a space at the first word. It sent no `START` and performed
no scan. That 100-second capture retained a repeated pre-READY fragment,
two damaged post-READY lines and zero post-READY reset markers. Raw bytes and
decoded JSONL agree; the damaged lines remain unexplained serial-path
evidence. The parser was corrected to use the complete private SSID, and the
helper now stops immediately on a rejected scope.

The corrected attempt used one continuous serial connection for its first
bounded passive `START` only. NVS restored a baseline and 2/4 events. The
scope was accepted. The session completed 3/3 windows with zero exact-target
observations, 360 ms coverage proxy, zero scan errors, `radio_off=1`, and
4,128 ms device session time. End free/minimum heap was 288,072/253,004 bytes.
Firmware reported `alert=raised reason=known_ap_not_seen`; `EVENTS` reported
3/4 retained records and cooldown armed with zero suppressed. The owner saw
readable `ALERT scoped not seen`, `Events 3/4`, and `IDLE 3/3 seen 0`, with no
clipping or shift. This verifies only that the **older scoped identity** was
not observed in three adequate sampled windows; it does not establish that
the phone was absent or that an attack occurred.

The helper mistakenly counted the just-recorded event line before the
`EVENTS` header as a fourth snapshot line, declared a false acceptance
failure and closed the port after 5.187 seconds. The private helper was fixed
to count only lines following `stored_events=`, but no further scan was run.
The required second `START` within the same connection was therefore not
performed; `alert=suppressed`, unchanged ring count and the suppressed OLED
label remain **unverified on hardware**. The first alert's deferred NVS save
was not observed before capture close; its persistence is unverified. The
corrected capture preserved a large repeated pre-READY burst, but had zero
damaged pre- or post-READY lines and no post-READY reset marker. Earlier
intermittent startup and post-READY damage remain unresolved. No
phase-complete tag was created.

## SENTINEL OLED restored-history board check — 2026-12-16 (IST)

The owner confirmed USB and the previously tested 3V3/GND/G22/G21 OLED wiring;
servo, buzzer and RFID were disconnected. One CP210x port was detected. The
ignored `spectre_smoke` build directory had disappeared, so an initial
PlatformIO upload stopped before flashing with a missing `.sconsign311.dblite`
parent directory. Recreating that ignored directory and rebuilding only
`spectre_smoke` passed at 44,480 bytes static RAM and 797,273 bytes application
flash. One upload then passed flash hash verification and reset the board.

A single private, 3.074-second serial capture opened the port, reset the board
and sent only `EVENTS` after READY; no `SCOPE`, `START`, scan or store-clear
command was sent. NVS reported `persistence_restore=ok baseline=1 events=2`.
The complete `EVENTS` reply reported 2/4 retained events, in order: earlier
normal presence and scoped identity not seen. The radio-off idle announcement
appeared before READY. Two CORE heartbeats followed READY; zero decoded lines
were damaged before or after READY in this short capture. The port closed.
This short clean startup does not resolve the prior intermittent pre-READY
damage or the separate earlier failed 600-second capture.

The owner visually confirmed `BLACKWALL SPECTRE`, `History only`,
`Events 2/4 Ch --`, `IDLE 0/3 seen 0`, coverage/errors and an increasing Up
value were visible, with no clipping or shift. `History only` correctly describes the
restored ring; it is not a new alert. This comparison uses the board's actual
restored 2/4 count, without assuming the prior NEXUS count persisted. New
result labels for presence, scoped absence, scan failure, poor coverage,
STOP and suppression have synthetic coverage but were not visually exercised
in this no-radio check. No phase-complete tag was created.

## SENTINEL OLED result view — 2026-12-16 (IST)

The SPECTRE OLED layout now shows BLACKWALL SPECTRE, the live window/seen
counts, a latest-result label, the retained event-ring count out of four and
channel, coverage/errors, and uptime. Labels distinguish scoped AP seen
(ordinary evidence), sampled scoped identity not seen (alert), scan failure,
poor coverage, operator STOP and a suppressed repeat. `SUPPR` means the
alert was printed over serial but added no event or NVS write. A boot with
restored events says `History only` until a new session completes; no baseline
says `No baseline`. A new START clears the previous current-result label.
No SSID or BSSID is sent to the OLED. Coverage remains the scan-duration
proxy, not continuous RF airtime. The ring count may precede its deferred
NVS save; serial `persistence_save=ok` confirms flash persistence.

Verification is software only. C++11 synthetic assertions for no baseline,
restored history, presence, absence, suppression with unchanged count,
scan failure, poor coverage, STOP and bounded 21-character rows passed with
the pinned Xtensa compiler; the existing channel and session/policy assertions
also passed. All four firmware environments compiled with `TEMP`/`TMP` under
ignored `.cache/tmp`. The first combined build hit the known missing
`serial_smoke/.sconsign311.dblite` parent-directory error before compilation;
creating that ignored build directory and retrying only `serial_smoke` passed.
`spectre_smoke` uses 44,480 bytes static RAM and 797,273 bytes application
flash. No firmware upload, OLED observation, radio session or headless board
check was run for this change. Visual readability, update timing and continued
serial behavior with the new view remain pending a short board check after
the OLED wiring is confirmed. Earlier completed evidence remains unchanged.

## Offline serial startup investigation — 2026-12-16 (IST)

No board, radio, upload or long serial retest was run. An offline analyzer
compared private `serial.raw` bytes with every newline-terminated decoded
`serial.jsonl` record in the latest alert capture and earlier affected and
clean captures. The files agree exactly, in order, including damaged records;
no host line duplication or silent filtering was demonstrated. A synthetic
chunk-splitting test also confirmed that the SPECTRE reader writes delivered
bytes before decoding and retains invalid UTF-8 in the raw file.

The latest alert capture has 2,407 complete raw lines and 25,069 raw bytes.
Before READY, 2,390 lines include 2,370 with decoding damage; after READY,
all 17 lines are free of decoding damage. Its most frequent eight-byte raw
line occurs 1,185 times, and 22,543 bytes precede the first `rst:` line.
The first reset marker was recorded at host +0.188 s and READY at +0.922 s.
Two earlier affected captures each repeat a fragment that matches the
**trailing bytes** of the preceding capture: 1,004 repeats of a 24-byte
fragment in the SENTINEL phone-off capture and 958 repeats of a 23-byte
fragment in the clean 600-second retest startup. These fragments are present
in the raw bytes, not introduced by JSONL parsing. Clean comparison captures
have roughly 18–19 pre-READY lines. The original failed 600-second capture's
ten damaged **post-READY** records remain a separate unresolved observation;
the subsequent 600-second retest had zero post-READY damage.

Host times mark serial read completion, not byte arrival. The installed
Windows Python reports `monotonic()` on a 15.625 ms tick and `perf_counter()`
on a 0.0001 ms resolution clock. Consequently many prior lines share one
host timestamp, and old timing does not establish an exact device byte rate.
Both capture helpers now use `perf_counter()` for future host timing; this
does not alter raw bytes or explain the repetitions. PySerial's local Windows
implementation purges RX/TX when opening, and the helpers pulse RTS to reset
before reading. The bursts appear before the new reset banner, so queued or
replayed serial-path data is plausible, but their origin cannot be assigned
to the ESP32, bridge, Windows driver, USB link or reset transition from these
captures alone. An explicit post-reset buffer purge would discard startup
evidence and was not added.

Verification: 11 synthetic host tests in `tests` passed, including three new
forensic tests and one new SPECTRE chunk-reader test; 12 serial-capture host
tests passed. The offline analyzer matched the latest and two earlier
affected raw/JSONL pairs. No physical diagnostic is currently necessary to
preserve or classify the evidence. Startup integrity remains unresolved.

## Scoped SENTINEL alert and NEXUS follower board check — 2026-12-16 (IST)

The owner confirmed USB plus the verified OLED wiring, with servo, buzzer and
RFID disconnected. One CP210x device was detected on COM9. An initial build
check failed before compilation because PlatformIO's ignored
`spectre_smoke/.sconsign311.dblite` directory was absent; a fresh build of
`spectre_smoke` alone passed with `TEMP` and `TMP` under ignored `.cache/tmp`.
The resulting alert-policy firmware uploaded once with verified flash hashes.

The owner enabled their 2.4 GHz phone hotspot and briefly connected the laptop
to confirm its current identity and channel. The BSSID had changed from the
valid NVS baseline; the channel still matched. No baseline or history was
cleared. NEXUS was started on localhost before one new ignored capture. That
capture scoped only the phone's **stored older identity** on the confirmed
channel. Three passive windows produced zero exact-target observations, zero
scan errors, 360 ms coverage proxy, 4,128 ms session elapsed and `radio_off=1`.
End free heap was 288,072 bytes; minimum heap was 253,004 bytes. Serial reported
`alert=raised reason=known_ap_not_seen`, then a complete `EVENTS` snapshot of
2/4 records. This is an adequate sampled absence of the older identity, not
proof of an attack or absence of the phone's new identity.

NEXUS changed from `waiting_for_capture`, generation 0 and zero events to
`complete`, generation 1 and two redacted timeline events. The older
`known_ap_seen` history record and new `known_ap_not_seen` record matched the
serial snapshot in order. Authenticated HTML, JSON and CSV each showed two
events without raw AP identifiers; an unauthenticated JSON request returned
401. The owner saw a readable OLED SPECTRE summary: IDLE, 3/3, seen 0, about
360 ms coverage, Err 0 and channel 6, without clipping. The OLED does not show
the SENTINEL reason or ring count, so those visual checks remain unverified.

The private capture is under `.cache/verification/live-alert-20261216-a/`;
its `serial.raw` SHA-256 is
`bf7ee140d8ae9355841897d04fef290f3c2886f1bba03d644ae9bfeac2ed71ed`.
Before READY, 2,390 lines included 2,370 with decoding damage; the most
repeated eight-character fragment occurred 1,185 times within a 0.75 s host
interval. This again suggests buffering or duplication in the serial path,
but its cause is unresolved. From READY onward, all 17 lines decoded cleanly:
three window records, one complete end record, no observed runtime reboot.
The capture closed before the deferred NVS save message, so this session does
not verify that new event's persistence. Earlier persistence evidence remains.

The phone hotspot BSSID change prevented a current-identity presence control
with the existing baseline. The capture helper resets the board on open, so a
second capture would not preserve the first alert's volatile cooldown state.
No `CLEAR STORED` was sent, no suppression or expiry was hardware-tested, and
the phone hotspot was turned off afterward. The physical router channel-change
gate remains pending. No phase-complete tag was created.

## NEXUS live capture follower — 2026-12-16 (IST)

The localhost, authenticated, read-only NEXUS server can follow a private
`serial.jsonl` capture on authorized requests. Its page refreshes every two
seconds; JSON/CSV read the latest complete four-slot `EVENTS` snapshot. Pending
lines or incomplete snapshots never replace the last valid view. Repeated
identical snapshots do not duplicate events. Malformed records invalidate the
pending snapshot, while truncation/replacement restarts parsing and preserves
the last valid view until a new complete ring arrives. Capture completion and
error states are exposed without raw identifiers. Per-file processing is capped
at 2 MB and 20,000 lines; retained lines and events are bounded.

The separate serial capture helper now accepts `--events` for an existing
persisted baseline and waits for the complete `EVENTS` response. NEXUS itself
never opens a COM port or sends firmware commands. Seven synthetic host tests
passed: the four prior parsing/redaction/escaping/access tests and three new
tests for appended/partial/duplicate/malformed snapshots, truncation,
replacement, completion/error/bounds, and authenticated routes after a live
update. Python syntax compilation passed. No board, hotspot, reboot, or live
serial capture test was run for this checkpoint. The operator must start a
separate authorized private `--events` capture for actual live data.

SENTINEL's five-minute alert cooldown is implemented and compiled, with
synthetic checks; it is not yet board-tested. NEXUS follows the event ring but
does not display the volatile suppression count. OLED/dashboard agreement,
physical router channel change and pre-READY serial repetition remain open.

## SENTINEL alert policy checkpoint — 2026-12-16 (IST)

The newly built firmware classifies an adequately sampled known-AP absence as a
visibility alert, scan failure and insufficient coverage as separate scan-health
alerts, normal presence as non-alert evidence, and operator STOP as a non-alert
operational event. A repeated alert of the same reason within 300,000 ms is
printed with reason, age, coverage, errors and a suppression count, but does
not consume a four-event ring slot or queue an NVS write. At the boundary or
when the reason changes, a new event is retained. Presence disarms cooldown;
STOP leaves it alone. `EVENTS` prints the in-RAM cooldown summary after the
unchanged version 1 event lines, preserving NEXUS import compatibility.

Cooldown state is deliberately volatile and resets on boot; restored NVS
events are historical evidence, not current cooldown state. A continuously
polled 64-bit extension of `millis()` handles its 32-bit wrap. The NVS record
version and layout are unchanged. See [SENTINEL](SENTINEL.md) for the exact
policy and limits.

Verification: synthetic C++11 static assertions passed with the pinned
classic-ESP32 compiler for normal presence, first alert, repeated alert inside
and at the cooldown boundary, changed reason, STOP versus scan failure,
reboot reset and uptime wrap. All four firmware environments compiled with
`TEMP` and `TMP` set to ignored `.cache/tmp`; `spectre_smoke` used 44,480 bytes
static RAM and 796,537 bytes application flash. Four NEXUS host tests passed,
including an EVENTS snapshot followed by the new cooldown status line. This
new policy has **not** been uploaded or tested on a board. Earlier hotspot
and persistence hardware evidence remains valid for the
previous firmware checkpoint. Physical router channel change, OLED/dashboard
agreement, a live board-to-NEXUS check and pre-READY serial repetition remain open.

## SENTINEL NVS checkpoint — 2026-12-16 (IST)

Firmware now uses a bounded, versioned, checksummed NVS blob for one baseline
and four events. Restore validates size, version, checksum, baseline identity,
ring bounds and event fields before exposing data. Absent, corrupt or
unsupported data reports a concise reason and starts with an empty baseline;
unreadable stored data blocks automatic overwrite. A different SSID/BSSID in
`SCOPE` is rejected while a baseline exists. Explicit `CLEAR STORED` removes
the NVS record and clears baseline, scope and ring. Saves are queued by a
baseline creation or recorded session and performed only when idle after at
least 750 ms; callers must observe `persistence_save=ok` before power removal.
See [SENTINEL](SENTINEL.md) for commands and limits.

Software verification: all four PlatformIO environments compiled using the
existing D:-local pinned toolchain. `spectre_smoke` used 44,440 bytes static RAM
and 795,481 bytes application flash. The board's `PERSIST TEST` passed synthetic
encode/decode, corrupt checksum, unsupported version, four-slot overwrite
order/capacity and changed-identity checks; it does not write NVS. The initial
boot reported `persistence_restore=absent` and reached READY.

Hardware persistence verification: one newly uploaded build used an owned
2.4 GHz phone hotspot identified privately from the laptop. One bounded
three-window passive session recorded 3/3 exact-target observations, zero
errors, 360 ms coverage proxy, 4,149 ms session elapsed, `radio_off=1`,
288,148 bytes free heap and 253,036 bytes minimum heap. It recorded one
`known_ap_seen` event and `persistence_save=ok events=1`. A separate serial-port
reset restored `baseline=1 events=1`; `EVENTS` returned 1/4 before and after
a synthetic conflicting `SCOPE` was rejected with the identity-lock reason.
The reboot probe sent no `START` and did not turn on the radio. Raw AP identity
and serial captures remain in ignored `.cache/verification/`. The initial boot
capture again contained damaged repeated bytes before READY (1,129 lines);
lines after READY were clean. The session and reboot captures reported zero
damaged lines. Startup repetition remains unresolved.

No earlier serial stability, OLED or hotspot on/off sequence was repeated.
At that checkpoint, cooldown and live NEXUS updates were still open; the
current host-tested implementation is described above. Physical router channel
change and OLED/dashboard agreement remain open. No phase-complete tag was created.

## NEXUS local snapshot checkpoint — 2026-12-16 (IST)

The first NEXUS view reads a completed ignored `spectre_session.py` capture
containing the firmware's existing `EVENTS` response. It imports the latest
complete snapshot of at most four ring events. The host tool does not open a
serial port or send device, scan or Wi-Fi commands; no firmware change was
needed. Raw SSID and BSSID fields are validated and discarded during import.
The localhost page shows a device-uptime timeline, and authenticated JSON/CSV
routes export the same redacted event fields. Dynamic page text is HTML-escaped.

The Python 3.11 standard-library server binds only `127.0.0.1`. Every route,
including unknown routes and rejected write methods, checks HTTP Basic access
with a local token stored under ignored `.cache/nexus/`; Host headers are also
limited to loopback names. The response forbids caching and framing. No token,
raw capture or local AP identifier is committed. Usage is in [NEXUS](NEXUS.md).

Verification: the D:-local Python passed syntax compilation and four synthetic
unittest methods covering bounded event parsing, complete ring snapshot order,
redaction, HTML escaping, JSON/CSV format, authentication for page/export and
unknown routes, read-only method rejection, and loopback binding/Host checks.
Importing one existing private board capture returned one redacted
`known_ap_not_seen` event. This is a host software and existing-evidence check;
NEXUS had **not** had a new board or reboot test at that checkpoint. It was a
static imported snapshot then; the live file follower is described above. At
that point the firmware ring and baseline were volatile. Current firmware has
NVS persistence and a synthetic-tested cooldown. OLED/dashboard agreement,
physical channel change and unresolved pre-READY serial repetition remain open.

## SENTINEL known AP event increment — 2026-12-16 (IST)

A version 1 baseline at this earlier checkpoint captured one scoped AP's
broadcast SSID, BSSID and expected channel. A same-identity channel rescope
retained it; a new SSID or BSSID cleared it and the event ring then. The current
NVS implementation rejects a new identity until explicit clear. Each bounded
three-window session
records a decision in a four-slot overwrite ring, available through `EVENTS`.
Each event contains the baseline snapshot, scan channel, windows completed,
adequate windows, seen count, scan errors, coverage proxy, session start uptime,
event uptime and a rule reason. `known_ap_not_seen` requires three completed
windows, no scan errors, at least 100 ms coverage proxy per window and no
exact-target observation. Scan errors, poor coverage and interrupted sessions
have separate reasons. A miss describes sampled visibility, not an attack or
proof of continuous absence. At this earlier checkpoint the baseline and events
were volatile; NVS validation and NEXUS had not yet been implemented.

The existing six synthetic channel-rule assertions and nine new **synthetic**
session assertions passed with the D:-local classic ESP32 C++11 compiler. The
new cases cover normal presence, adequate not-seen windows, scan error, poor
coverage, operator STOP, changed BSSID, missing baseline and the event memory
bound. `spectre_smoke` compiled with the pinned toolchain at 44,384 bytes
static RAM and 789,465 bytes application flash. No new dependency was added.

The first upload stopped when the chip ceased responding shortly after
application flashing began; that log is preserved privately and the cause is
unknown. After the owner reseated USB with only the OLED attached, the recovery
upload completed with verified flash hashes. The owner enabled their phone's
2.4 GHz hotspot and briefly connected the laptop to identify its current exact
scope. One bounded on-session observed the target in 3/3 windows, reported
zero errors, 360 ms coverage proxy and `radio_off=1`, then emitted a version 1
`known_ap_seen` event with 3/3 adequate windows. `EVENTS` returned the same
record from a 1/4 occupied ring. End free heap was 288,204 bytes; minimum heap
was 253,092 bytes. The raw capture and identifiers remain ignored on D:.
After the owner confirmed the hotspot was off and the laptop was back on the
home router, one bounded off-session reported `target=not_seen` in all 3/3
windows. It reported zero scan errors, 3/3 adequate windows, 360 ms coverage
proxy and `radio_off=1`, then emitted a version 1 `known_ap_not_seen` event.
`EVENTS` returned the same record from a 1/4 occupied ring. End free heap was
288,204 bytes; minimum heap was 253,092 bytes. This is a sampled known-AP
not-seen event, not proof of continuous absence or an attack. A physical router
channel-change pass remains pending.

The off capture also contained 1,073 pre-READY startup lines, including 1,004
repeats of a truncated fragment matching the earlier heap heartbeat. From
READY onward, 17 serial lines contained one complete session and event with no
replacement-character corruption or observed reset. The origin of the startup
repetition is unresolved. The repeated fragment alone accounts for over 25 KB
of data host-stamped within about 47 ms, faster than fresh transmission at
115200 baud, which points to buffered or duplicated serial-path data rather
than a measured runtime reboot. The raw capture is retained privately and was
not edited or discarded.

## Phone hotspot scoped on/off/on and SENTINEL software increment — 2026-12-15/16 (IST)

The owner selected the phone's 2.4 GHz hotspot mode and briefly connected the
laptop to identify its broadcast SSID, exact BSSID and channel. The already
uploaded SPECTRE firmware ran three separate, explicitly scoped, three-window
passive sessions through the CP210x port; no firmware was reflashed. With the
hotspot on, all 3/3 windows observed the exact target, with zero errors and
`radio_off=1`. After the owner turned the hotspot off, 3/3 windows reported
`target=not_seen`, zero observations, zero errors and `radio_off=1`. The phone
hotspot's BSSID changed when turned back on, while its SSID and 2.4 GHz channel
remained the same. After the laptop confirmed the new BSSID, a session scoped
to that new identity observed it in all 3/3 windows, again with zero errors
and `radio_off=1`. Each session reported 360 ms total coverage proxy. All
three captures had zero damaged lines. The owner then reconnected the laptop
to the home router and turned off the hotspot.

This demonstrates bounded present/not-seen observations and reappearance of
the owner's phone hotspot. It does not establish continuous absence, a
missing-device alert, same-BSSID recovery, or detection of a router channel
change. The firmware implements no missing-device event. The router's manual
channel controls and credentials are unavailable; its physical channel-change
gate remains **pending**. The hotspot SSID/BSSIDs, exact channel and raw serial
records remain only in ignored local `.cache/verification/` evidence.

The next-roadmap SENTINEL increment adds an optional volatile baseline-channel
comparison for exact-target observations. A new `SCOPE` clears the baseline;
`BASELINE` is accepted only after a scope is set and while idle. The rule emits
changed/unchanged/insufficient-evidence results with observed coverage, but
does not scan other channels automatically, persist a baseline, or infer
absence. Six compile-time assertions using **synthetic** channel observations
passed with the D:-local classic ESP32 C++11 compiler: unchanged, changed,
wrong target, zero coverage, missing baseline and invalid channel. The
`spectre_smoke` firmware compiled with the pinned toolchain at 44,088 bytes
static RAM and 788,137 bytes application flash. This new SENTINEL code is
**compiled only**: it was not uploaded or hardware tested. It is not a Phase 2
channel-change hardware pass or a completed Phase 3 baseline.

## SPECTRE operator STOP — 2026-12-15 (IST)

Before testing, the laptop's current 2.4 GHz connection still matched the
owner-authorized exact AP scope, and CP210x enumerated on COM9. The existing
firmware was used without reflashing. One private, bounded 115200-baud serial
session sent `SCOPE`, `START`, then `STOP` immediately after the first window
record while the three-window session was still active. That first record
matched the exact authorized scope. Host STOP transmission was 188 ms after
the start record; the end record arrived 31 ms later, well before the second
window's scheduled start. The device reported `end=operator_stop`, 1/3 windows,
one observation, zero errors, 249 ms elapsed, and `radio_off=1`. A CORE
heartbeat followed. The capture contained no damaged lines.

The first completed window calls `WiFi.scanDelete()` before command handling,
and STOP's `radioOff()` path calls it again before requesting `WIFI_OFF`.
Free heap rose from 255,208 bytes in the observation to 288,552 bytes at STOP;
minimum heap was 253,456 bytes. This supports successful cleanup, although
the serial protocol does not expose the SDK's internal scan-result count after
deletion. The router's local admin page required login; manual 2.4 GHz channel
controls have not yet been confirmed. No router setting was changed.
Private identifiers and raw evidence remain under ignored `.cache/verification/`.

## SPECTRE OLED-connected board session — 2026-12-15 (IST)

With USB power off, the owner reconnected only the OLED using the previously
tested GND/3V3/G22/G21 wiring and confirmed all four labels before restoring
USB. Servo, buzzer and RFID stayed disconnected. CP210x enumerated on COM9.
The laptop's connected 2.4 GHz AP still matched the authorized exact scope
immediately before the session. The already uploaded SPECTRE firmware announced
its idle prompt, so it was used without reflashing. Identifiers and raw serial
evidence remain in ignored `.cache/verification/`, outside Git.

One 115200-baud serial connection sent `SCOPE` and `START` for one bounded,
three-window passive session. OLED I2C address 0x3c acknowledged and display
initialization commands were sent. All three windows returned one observation
matching the authorized SSID, BSSID and channel; no other AP records appeared.
Scan durations were 224, 124 and 124 ms against a 120 ms maximum configured
channel dwell per window; reported coverage proxy totaled 360 ms. Device
session time was 4,140 ms; host start-to-end delivery was 4.141 seconds.
Observation free heap was 255,204–255,208 bytes; minimum heap reached 253,440
bytes. End free heap was 288,552 bytes. The device reported zero errors,
`end=complete` and `radio_off=1`; the capture had no damaged lines or observed
runtime reset, and a CORE heartbeat followed completion.

The owner saw readable BLACKWALL/SPECTRE text, counts changing during the
session, and the final IDLE, 3/3, seen 3, coverage and zero-error summary,
without clipped or shifted text. This verifies the OLED summary for this
module; its exact controller, resolution and manufacturer rating remain
unidentified. Phase 2 remains open: controlled channel-change detection and
operator STOP behavior have not been hardware tested. Passive scanning is
configured through the installed API; an independent RF transmission check
has not been performed.

## SPECTRE headless board session — 2026-12-15 (IST)

The owner confirmed USB-only operation with OLED, servo, buzzer and RFID
disconnected. Immediately before the radio session, the laptop's connected
2.4 GHz AP matched the owner-authorized broadcast SSID, exact BSSID and channel.
Those identifiers and all raw serial records remain only in ignored local
evidence under `.cache/verification/`.

The `spectre_smoke` build passed with 44,080 bytes static RAM and 787,565 bytes
application flash. The first upload lost chip communication partway through
flashing at 115200 baud; its cause is unknown and no session started. The
required recovery upload passed at 57600 baud with flash hashes verified. The
same firmware then completed one explicitly scoped passive session through one
115200-baud serial connection.

Hardware result: three of three windows completed, with one exact-scope
observation in each and no other AP records. Scan durations were 224, 124 and
122 ms; configured maximum channel dwell was 120 ms per window. The reported
coverage proxy was 360 ms total. The device reported zero session errors,
`end=complete`, and `radio_off=1` after requesting `WIFI_OFF` and checking
`WiFi.getMode()`. Device session elapsed time was 4,138 ms; host start-to-end
delivery was 4.156 seconds. Observation free heap was 256,228 bytes in each
window; minimum heap reached 253,972 bytes. End free heap recovered to 289,564
bytes. The capture contained no damaged lines or observed runtime reset.
The absent OLED reported no I2C ACK and serial output continued, including a
heartbeat after completion. This headless run does not verify the OLED SPECTRE
summary; its visual acceptance remains pending until a separately authorized
OLED-connected session is appropriate. No observed change is interpreted as an
attack or anomaly.

## CORE/SPECTRE compile checkpoint — 2026-12-15 (IST)

Fetched and fast-forwarded clean local `main` from `417e312` to the owner's
expanded-plan commit `7b22c88` before editing. No local changes were overwritten.
The installed Arduino ESP32 2.0.17 `WiFiScan.h` declares
`scanNetworks(..., passive = false, ...)`; its local implementation selects
`WIFI_SCAN_TYPE_PASSIVE` when the third argument is true. The new
`spectre_smoke` calls it with `async=true`, `show_hidden=false`,
`passive=true`, 120 ms maximum dwell, one configured channel and one exact
BSSID filter. It does not call `WiFi.begin` or associate.

Boot leaves the radio off. A serial `SCOPE BSSID CHANNEL SSID` command validates
the target's unicast BSSID, channel 1–13 and 1–32 byte broadcast SSID; `START`
is separate and required for each session. `STOP` ends early. The one-session
cap is three windows, 120 ms dwell per window, 2,000 ms between window starts,
1,000 ms timeout per window and at most one retained target observation per
window. The coverage value is a capped per-channel dwell estimate for completed
windows, not continuous RF visibility or proof of AP absence. The code emits
channel, RSSI, advertised auth value, device observation time, scan/coverage
duration, errors and free/minimum heap over serial, plus a
compact OLED summary. It deletes scan results and requests `WIFI_OFF` at exit.
The OLED and heartbeat code paths remain the existing implementation.

Compilation: `spectre_smoke` built locally with the D:-local pinned toolchain;
static RAM 44,080 bytes and application flash 787,537 bytes. Firmware SHA-256:
`bb6ff2881d0d7149919055d0eb5aa771c20b39f3412d5746eae8ad620d24286f`.
Existing pinned OLED libraries were reused locally with file hash verification.
The existing serial, I2C and OLED smoke environments also rebuilt successfully
after integration. Build logs are ignored under `.cache/verification/`.
Radio behavior, runtime heap, scan coverage, clean stop and OLED summary are
**not hardware tested**. The owner will provide router scope later; no radio
upload or scan has been performed. Existing USB serial and OLED bench evidence
below is preserved without repetition.

## OLED absent-display recovery — 2026-12-15 (IST)

After the owner confirmed readable BLACKWALL/uptime/heap pixels, USB was
disconnected. The owner removed all four OLED wires with power off, then
reconnected USB with no peripheral attached. No firmware was reflashed. COM9
again enumerated as CP210x 10C4:EA60. The same `oled_smoke` image reported:

```text
[I2C] address=0x3c status=2 (0=ACK)
[I2C] address=0x3d status=2 (0=ACK)
[OLED] No ACK at 0x3c; serial continues
[CORE] READY
```

The bounded 20.016-second capture then recorded 20 complete heartbeats, zero
damaged runtime lines, no observed uptime gap over 1.5 seconds, no reset/fault
message, and constant free/minimum heap of 347,360 / 342,088 bytes. Its short
duration intentionally does not constitute another ten-minute stability test.
The port closed cleanly. Private raw/timestamped evidence and summary are in
`.cache/verification/serial-20261215-011536/`; all recorded raw file hashes
were independently rechecked. Raw serial SHA-256:
`a8a1475b823401b1f670b4a0552f6c6c36de463ce0c5eb2a257e4053c3fda117`.

Functional Phase 1 gates now observed: USB-only 600-second serial stability,
targeted OLED address ACK, readable unclipped updating display, and serial
continuity with the display absent. The exact OLED controller, pixel geometry
and manufacturer voltage specification remain unidentified. Do not label those
specifications confirmed or create a phase-complete tag from the present record.

## OLED bench tests — 2026-12-15 (IST)

The owner confirmed the ESP32 was unpowered while connecting only the OLED by
printed labels: OLED `GND` to ESP32 `GND`, `VDD` to `3V3`, `SCK` to `G22`, and
`SDA` to `G21`. Servo, buzzer and RFID remained disconnected. The owner then
reconnected USB. COM9 was freshly identified as the CP210x 10C4:EA60 adapter.

The existing `i2c_smoke` image rebuilt and uploaded successfully, with esptool
verifying written hashes. Its startup serial output reported an ACK at `0x3c`
and status 2 (no ACK) at `0x3d`. A bounded 20-second capture recorded 20 valid
heartbeats, no damaged runtime line and no reset/fault message. The short
capture is evidence of this bench test, not a repeated ten-minute acceptance.
Raw evidence: ignored `.cache/verification/serial-20261215-011146/` and
`.cache/verification/upload-i2c-COM9.log`. The I2C firmware SHA-256 is
`f99f903f456b6c077e44d5187ad09b6ce27e413f53a597ab443ef19d4e40eb3a`.
The ACK confirms an address response, not a controller or geometry.

The existing pinned Adafruit SSD1306 128x64 configuration at `0x3c` was selected
as a provisional compatibility trial based on the matching PCB report and the
observed address; the controller and resolution are not yet independently
identified. `oled_smoke` rebuilt and uploaded with verified write hashes. Its
startup reported `[OLED] Commands sent; confirm readable pixels visually` and
`[CORE] READY`. A 20-second capture recorded 20 valid heartbeats, no runtime
corruption or reset/fault message, and constant free/minimum heap of 346,320 /
341,048 bytes. The owner physically confirmed readable BLACKWALL, increasing
`CORE up`, and readable Heap with no clipping or shift. This verifies practical
compatibility of the trial driver/layout, but does not identify the actual
controller part number. Absent-display recovery is recorded above.
Evidence: ignored `.cache/verification/serial-20261215-011327/`,
`build-oled-physical-prep.log`, `upload-oled-COM9.log`. OLED firmware SHA-256:
`d7582f0cf0107b7711edee58807f182a20957a5779e5e32328be9557b254bccf`.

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
