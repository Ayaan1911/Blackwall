# Verification status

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

## Next acceptance gate

1. Record a successful build with its commit and environment. GitHub Actions proves
   a runner build, not a successful Windows toolchain installation.
2. Upload `serial_smoke` with external modules disconnected.
3. Observe 10 minutes without unexplained resets, progressive heap loss or heartbeat
   gaps over 1.5 seconds; record banner/reset reason/flash size.
4. Verify OLED labels/specification, then run I2C and display smoke tests.
5. Record visible output and absent-display recovery before completing Phase 1.

For each phase, add commit, hardware/power/wiring, acceptance checks and actual
result. Label simulated, unverified or deferred results. CI alone cannot complete
a physical acceptance gate.
