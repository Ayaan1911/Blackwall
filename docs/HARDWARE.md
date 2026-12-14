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

### Photo review for the reference OLED — 2026-12-15

The front photo, with the screen upright and its connector at the top, shows
`GND`, `VDD`, `SCK`, `SDA` left to right. The back photo reads approximately
`RG0.96 IIC V2.0` and `24.7x27x1.2`; it shows four soldered header pins, a
30-contact display flex and populated passives. The ESP32 front photo shows
printed `G22`, `G21`, `GND` and `3V3` labels on accessible male headers.
These observations support an I2C module and the mapping below. `SCK` is the
clock line on this module; it is not an instruction to use SPI. The photographs
do not expose an IC marking or prove the controller, pixel geometry or supply
range. A separate build with the same PCB marking and pin order reports 3.3 V
operation and SSD1306 128x64, but that is reference evidence for a lookalike,
not proof of this specimen:
https://github.com/InsertCart/smartwatch-with-sensors-and-OLED-screen-data-using-nRF

For a conservative initial I2C probe, connect only this OLED to the ESP32 with
USB unplugged. Use 3V3 for `VDD`; never use 5V/VIN. This keeps the OLED supply
and any pull-ups no higher than the ESP32's 3.3 V domain. Use female-to-female
jumpers directly on the photographed male headers if they fit securely; the
breadboard is optional. Read each printed label at both ends before connection.
Wait for the owner's completed-wiring confirmation before applying USB power.

| Verified OLED label | Classic ESP32 connection |
| --- | --- |
| GND | GND |
| VDD (reference module; 3.3 V-only provisional test) | 3V3 |
| SCK (I2C clock on this four-pin module) | GPIO22 / G22 |
| SDA | GPIO21 |

Run `i2c_smoke` once. Status 0 is ACK; all other results need investigation.
The probe covers 0x3c/0x3d only and does not identify the controller. Check a
part number/module specification and confirm geometry before `oled_smoke`.
If the verified display is SH1106/128x32, revise the driver/configuration first.

Missing OLED must not stop serial output. ACK plus software initialization does
not prove pixels were drawn: inspect and record the screen physically.

The owner subsequently confirmed that the provisional SSD1306 128x64 firmware
showed readable BLACKWALL, increasing uptime and Heap without visible clipping
or shift at 3.3 V. After a power-off disconnect, the same firmware reported no
ACK at either probed address and continued serial heartbeats. These observations
establish practical compatibility for this test, not the hidden controller's
part number, exact pixel geometry or manufacturer supply rating. See STATUS.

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
