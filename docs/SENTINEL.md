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
