# SENTINEL baseline and history

Use only an AP you own or are authorized to observe. `SCOPE BSSID CHANNEL SSID`
sets an exact, passive, three-window observation target. `BASELINE CHANNEL`
creates the one-AP version 1 baseline from that scope. Use the AP's expected
channel for `BASELINE`; the scan uses the `SCOPE` channel. `START` begins one
bounded session. `STOP` ends it early. `EVENTS` prints the oldest-to-newest
four-event ring while idle. These commands use the 115200 baud USB serial
console; radio remains off until `START`.

NVS stores one fixed-size, versioned, checksummed record containing the
baseline and up to four events. A baseline change or completed event queues a
single save, performed by the idle main loop after at least 750 ms. A running
scan never writes flash; neither callbacks nor heartbeats write flash. Wait for
`[SENTINEL] persistence_save=ok` before removing power. A failed save blocks
further saves and reports `failed`. Boot prints `persistence_restore=ok`,
`absent`, `corrupt`, `unsupported_version`, `unsupported_size`, or an I/O error.
Unreadable or unsupported stored data is not used or overwritten automatically.
Event timestamps are device uptime from the original boot, not wall-clock time.

After a baseline exists, `SCOPE` with a different SSID or BSSID is rejected
with `baseline_identity_locked_clear_required`; the old baseline and history
remain. The same identity may be scoped on another channel. `BASELINE` also
rejects replacing an existing baseline. To intentionally discard both baseline
and history, stop any session and send `CLEAR STORED`. Confirm
`persistence_clear=ok` before setting a new scope and baseline. This removes
the NVS key and clears RAM. `PERSIST TEST` runs synthetic in-RAM serialization,
validation, ring-order and identity checks without scanning or writing NVS.

`known_ap_not_seen` means the target was not observed in three adequate scan
windows. It does not prove continuous absence or an attack. Scan errors,
insufficient coverage and an interrupted session have separate reasons.

## Alert policy

An adequate `known_ap_not_seen` result raises a visibility alert. `scan_failed`
and `coverage_insufficient` raise separate scan-health alerts; neither is
described as AP absence. `known_ap_seen` is retained as evidence with
`alert=none` and ends the previous alert condition. An interrupted session,
including operator `STOP`, is retained as an operational event with
`alert=none`. These labels describe measurements, not attacks.

The first alert of a reason is retained in the four-event history. Another
alert of that same reason within **300,000 ms (five minutes)** is reported over
serial as `alert=suppressed` with its reason, age, coverage, errors and running
suppression count; it does not consume a ring slot or write NVS. `EVENTS`
includes the latest in-RAM suppression count and uptime after its event lines.
At the cooldown boundary, or when the alert reason changes, a new alert is
retained and the count restarts. A normal seen observation disarms cooldown so
a later absence is a new alert. Operational STOP does not change cooldown.

Cooldown state and suppression counts are **volatile**. Boot explicitly resets
them, while restoring the older event ring as history; the first new alert
after reboot is eligible immediately. Uptime is extended from the continuously
polled 32-bit `millis()` clock, so its wrap does not shorten or extend the
five-minute interval. Historical event timestamps remain 32-bit boot uptime;
they are not wall-clock times and cannot order events across reboots on their
own. The existing NVS version 1 record is unchanged. Capturing serial output
preserves the per-session suppression explanation; a reboot clears the in-RAM
count.

## OLED result view

On the provisional 128-by-64 display, the SPECTRE page keeps its window/seen
count, coverage proxy, error count, channel and uptime. Its result row says
`Scoped AP seen` for normal evidence; `ALERT scoped not seen` only when the
exact scoped identity was not observed across all three adequate sampled
windows. `ALERT scan failed` and `ALERT poor coverage` do not assert absence.
`Operator STOP` is operational, not an alert. `SUPPR ...` means an equivalent
alert was suppressed by cooldown: the visible `Events n/4` ring count does
not rise and no new event is saved. `History only` after reboot denotes
restored events, not a new observation. `No baseline` is explicit. The page
never displays SSID or BSSID. The ring count reflects RAM immediately; wait
for serial `persistence_save=ok` before treating the latest change as saved
to NVS. These new labels have software verification only until an operator
confirms readable, updating pixels on the connected module.
