# Hardware verification and first bench session

The retrieved photo shows an ESP32-style DevKit, RC522-labelled board, four-pin
OLED, SG90-labelled servo, three-pin buzzer module, blue fob, resistors and breadboard.
The photo does not establish silicon revision, actual flash, OLED controller,
resolution, pin order, fob frequency, buzzer electrical requirements or supply capacity.

## USB-only first

Disconnect external modules, including the servo, before connecting USB. Use a
data-capable cable. The observed adapter is Silicon Labs CP210x, USB VID:PID
10C4:EA60, COM9. COM3–COM8 were Bluetooth ports; do not probe them.

Close serial monitors before Probe/Upload. Chip ID and flash ID are non-writing
ROM-loader queries, but may reset the board. With esptool 4.11.0 they are named
`chip_id` and `flash_id` (newer online documentation uses hyphens).
If Windows says access denied before `Connecting...`, BOOT cannot fix a Windows
port-open failure. A timeout after the port opens is a separate bootloader issue:
hold BOOT while connection starts, release once connected. Never erase or burn
eFuses to resolve an access-denied error.

## OLED only after USB-only acceptance

Power down before wiring. Read the labels on your module rather than assuming
physical pin order. Verify the module supports 3.3 V and that bus pull-ups do not
raise ESP32 inputs above 3.3 V.

| Verified OLED label | Classic ESP32 connection |
| --- | --- |
| GND | GND |
| VCC (3.3 V capable module only) | 3V3 |
| SDA | GPIO21 |
| SCL | GPIO22 |

Run `i2c_smoke` once. Status 0 is ACK; all other results need investigation.
The probe covers 0x3c/0x3d only and does not identify the controller. Check a
part number/module specification and confirm geometry before `oled_smoke`.
If the verified display is SH1106/128x32, revise the driver/configuration first.

Missing OLED must not stop serial output. ACK plus software initialization does
not prove pixels were drawn: inspect and record the screen physically.

## Future pin reservation — no wiring instruction yet

| Peripheral | Candidate GPIO | Gate |
| --- | --- | --- |
| RC522 SPI | SCK18 / MISO19 / MOSI23 / CS27 / RST26 | 3.3 V module; wiring review and driver phase |
| OLED I2C | SDA21 / SCL22 | Controller and pin labels verified |
| SG90 signal | 25 | Supply/current/ground and mechanical travel verified |
| Buzzer signal | 33 | Module input/drive requirements verified |
| Local touch confirm | 32 | Touch calibration and deliberate-gesture checks |

RC522 `SDA` often means SPI chip-select in this mode; it is not the OLED's I2C SDA.
The attendance code used CS5/RST4; do not blindly reuse its wiring. These proposed
pins avoid common boot strapping pins and leave GPIO6–11 (flash) and UART0 alone;
verify against the actual DevKit before adopting them. No servo or buzzer code
is present, and no safe servo supply has been established.

## Record after each test

Board/module markings; COM port/USB adapter; chip model/revision; flash ID/bytes;
firmware environment/hash; wiring/power source; serial capture; 10-minute result;
OLED controller/address/resolution and visible result; all unverified assumptions.
