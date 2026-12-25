# ESP32-S31-WROOM-1 on the LilyGo T5 EPD47

Replacing the ESP32-S3-WROOM-1 on a T5 EPD47 (schematic V2.3 or V2.4) with an ESP32-S31-WROOM-1.

**Status (2026-12-25): the firmware builds. Nothing has run on hardware, and no board has been modified.**
Entries marked **[datasheet]** could not be checked, because the module datasheet was not reachable:
<https://documentation.espressif.com/esp32-s31-wroom-1_wroom-1u_datasheet_en.html>

| Environment | Chip | Framework | Use |
| --- | --- | --- | --- |
| `lilygo-epd47-s3` | S3 | Arduino 2.0.17 | shipping firmware |
| `lilygo-epd47-s3-idf6` | S3 | Arduino 4.0.0 / ESP-IDF 6.1.1 | test the new framework on the unmodified board |
| `lilygo-epd47-s31` | S31 | Arduino 4.0.0 / ESP-IDF 6.1.1 | the modified board |

The last two need PlatformIO Core 6.2.0 or later. CI still installs 6.1.19, so it does not build them.

General chip differences and the full pad table:
[esp32-s3-to-s31.md](../tools/esp32-agent-kit/skills/esp32-target-port/references/esp32-s3-to-s31.md).

## Hardware changes

Order a module with **16 MB flash**. PSRAM is inside the S31 package.

### 1. Wake wire (needed to wake with the button)

Only GPIO0-7 can wake the S31 from deep sleep. The button is on pad 23, which becomes GPIO38. All eight wake pins are
already in use, so the button borrows one: SD MOSI on pad 8 (GPIO0).

```
pad 8 (SD MOSI, GPIO0) ---[ 1 kOhm ]---|>|--- pad 23 (button, GPIO38)
                                      BAT54
                               anode <-  -> cathode (band)
```

- **Asleep:** `R5` (10 kOhm) holds MOSI high. Pressing the button pulls GPIO0 to about 0.6 V, which wakes the chip.
- **Awake:** GPIO0 is an SPI output, so a press only draws about 3 mA through the resistor. The diode keeps SD traffic
  from looking like a button press. The firmware still reads the button on GPIO38.
- **The diode must be a Schottky type** (BAT54, BAT43 or similar). With a 1N4148 the pin stops near 0.9 V, which is above
  the usual 0.825 V limit for a logic low **[datasheet]**.
- MOSI is the only suitable net. It is an output with a pull-up. The I2C lines, MISO or a display line would cause bus
  errors or a short between two outputs.

Without this wire everything else works, but only the RESET button (`S5`) wakes the board.

### 2. Battery wire (needed for the battery reading)

Pad 22 becomes GPIO37, which has no ADC. Wire it to **pad 29** (GPIO43, ADC1), which is not connected on this board.
The firmware leaves GPIO37 as an input.

The S31 ADC measures up to about 2.0 V, and the divider gives 2.1 V at 4.2 V. Lower the bottom resistor from 100 kOhm to
82 kOhm, or solder 470 kOhm across it, so that 4.2 V reads as 1.89 V. In V2.4 it looks like the top resistor is `R29`
and the bottom one `R32`: **confirm with a meter** that the one you change goes to GND.

### 3. Pull-up for download mode (recommended)

Download mode needs GPIO61 (the BOOT button) low **and GPIO60 high**. GPIO60 is on pad 26, which has no pull-up. Add
10 kOhm from pad 26 to `VDD3V3`. Do not use pin 1 of `P4` for this: it is a switched rail, off at boot.

### 4. Check under the module

The S31 has extra pads (42-61) underneath. The board must have no exposed copper or open vias there.

### If you redesign the board instead

No diode is needed. Put the button on pad 7 (GPIO5) and move `EP_D7` to pad 23 (GPIO38), since display data can use any
GPIO. Put the battery divider on pad 29. Swapping touch INT with `EP_D6` (pad 6, GPIO4) would also allow wake by touch.

## Net map

From the LilyGo schematics and Espressif's KiCad symbols. **HARDWARE GATE:** check it against your board before soldering.
In code: `lib/Board_EPD47/pin.hpp`, and `scripts/patch_lilygo_epd47.py` for the display lines.

| Net | Pad | S3 GPIO | S31 GPIO | Wake | Note |
| --- | --- | --- | --- | --- | --- |
| `EP_D4` | 4 | 4 | 2 | yes | |
| `EP_D5` | 5 | 5 | 3 | yes | |
| `EP_D6` | 6 | 6 | 4 | yes | |
| `EP_D7` | 7 | 7 | 5 | yes | |
| SD MOSI | 8 | 15 | 0 | yes | **also the wake pin**, `R5` pull-up |
| SD MISO | 9 | 16 | 1 | yes | |
| I2C SCL | 10 | 17 | 6 | yes | touch, RTC |
| I2C SDA | 11 | 18 | 7 | yes | touch, RTC |
| `EP_D0` | 12 | 8 | 35 | | |
| USB D- / D+ | 13 / 14 | 19 / 20 | 33 / 34 | | USB Serial/JTAG on both chips |
| `EP_D3` | 15 | 3 | 20 | | |
| `STR_IO0`, second pad | 16 | 46 | 21 | | same net as pad 27, must stay an input |
| RTC INT | 17 | 9 | 22 | | 10 kOhm pull-up |
| External MOSI | 18 | 10 | 23 | | |
| SD SCLK | 19 | 11 | 24 | | |
| `CFG_CLK` | 20 | 12 | 25 | | 74HCT4094 clock |
| `CFG_DATA` | 21 | 13 | 36 | | KiCad marks GPIO36 with an unexplained asterisk **[datasheet]** |
| Battery divider | 22 | 14 | 37 | | no ADC: change 2 |
| Button `SENSOP_VN` | 23 | 21 | 38 | | cannot wake: change 1 |
| Touch INT | 24 | 47 | 39 | | |
| External IO48 | 25 | 48 | 40 | | |
| External IO45 | 26 | 45 | 60 | | strapping: change 3 |
| `STR_IO0` / BOOT | 27 | 0 | 61 | | 74HCT4094 strobe, and strapping: low enters download mode |
| not connected | 28, 29, 30 | 35, 36, 37 | 42, 43, 44 | | pad 29 becomes the battery input |
| `EP_CKV` | 31 | 38 | 45 | | |
| External CS | 32 | 39 | 46 | | |
| `EP_STH` | 33 | 40 | 47 | | |
| `EP_CKH` | 34 | 41 | 54 | | |
| SD CS | 35 | 42 | 55 | | |
| U0RXD / U0TXD | 36 / 37 | 44 / 43 | 59 / 58 | | |
| `EP_D2` | 38 | 2 | 56 | | |
| `EP_D1` | 39 | 1 | 57 | | |

`EP_LE`, `EP_STV`, `EP_MODE`, `EP_OE` and the panel power enables come from the 74HCT4094, not from the module.

## How the three blockers were solved

**Deep-sleep wake.** Hardware change 1, plus a separate `BoardPins::PowerWake` pin. A `static_assert` now stops the build
if that pin cannot wake the chip, and a rejected wake source is logged. Waking by EXT1 leaves the pad held, so
`prepareSdBus()` releases it before SPI starts. Otherwise the SD card would fail after every wake.

**Display driver.** This board does not use M5GFX. The LilyGo driver uses the i80 LCD peripheral, which the S31 has.
`scripts/patch_lilygo_epd47.py` ports the pinned version at build time, in the two new environments only. It also fixes
two timing faults in the driver's ESP-IDF 5 code: row pulses were queued without waiting for the previous one, and the
line buffer was overwritten while it was being sent.

**Framework.** Arduino 4.0.0 / ESP-IDF 6.1.1 comes from pioarduino, used only by the two new environments. The shipping
ones stay on `espressif32@6.13.0`. The code differences are in `src/network/` (SHA-256, WebDAV overloads, a renamed header).

**Board ID.** The S31 image is marked `epd47-s31`, not `lilygo-epd47-s31`. The update check searches for a substring, so
S3 boards in the field looking for `lilygo-epd47-s3` would have accepted and installed an S31 image.

## Bring-up checklist

Do these in order and stop at the first failure. Read logs with `python3 scripts/debugging_monitor.py`.

### HARDWARE GATE 1: new framework on the unmodified board

Do this **before** desoldering anything. It tells a framework fault from a chip or soldering fault.

```bash
pio run -e lilygo-epd47-s3-idf6 -t upload
```

Check the display (full refresh, page turns, greyscale image), touch, SD card, battery percentage, Wi-Fi file transfer,
WebDAV, and sleep and wake with the button. To go back, upload `lilygo-epd47-s3`.

### HARDWARE GATE 2: the modified board

With the module fitted and before connecting USB, measure that `VDD3V3` is not shorted to GND. A new module has empty
flash, so it should appear on USB by itself. If not, hold BOOT and press RESET.

```bash
pio run -e lilygo-epd47-s31 -t upload
```

| Step | Do | Expect |
| --- | --- | --- |
| Boot | power on | `Hardware detect: LilyGo EPD47 ESP32-S31`, no reboot loop |
| PSRAM | none | `EPD47 display initialized` and no `Failed to allocate EPD47 framebuffers` |
| I2C | none | `Touch detect: 1`, correct clock |
| SD card | insert a card | `SD card detected` |
| Display | open a book, turn pages, view a greyscale image | sharp rows, no shifted or doubled lines, even grey |
| Button | press while an SD copy is running | press is registered, no SD error |
| Battery | compare with a meter on the battery | within about 50 mV |
| Sleep | **unplug USB**, then sleep. Debug builds do not sleep while a serial monitor is connected | no `Wake source rejected` in the log beforehand |
| Sleep current | measure in series with the battery | no higher than the S3 board |
| Wake | press the button, ten times over | wakes every time, and the SD card still mounts |
| Reset | press RESET while asleep | boots |
| Radio | file transfer over Wi-Fi, then an SD update | works. An `lilygo-epd47-s3` image must be **rejected** |

## Still open

- **[datasheet]** Logic-low limit, default pulls on GPIO60 and GPIO61, the GPIO36 asterisk, supply current, module outline
  and antenna clearance.
- The 74HCT4094 runs from 3.3 V, below its rated supply. That already works with the S3. The S31 port adds 50 ns of setup
  and hold time to its data lines.
- The image fills 89% of the 6.25 MB app partition, slightly more than on the S3.
- `t5s3-pro` has not been moved to the new framework. It uses M5GFX and the removed `ledcSetup` API.
