# ESP32-S31-WROOM-1 on the T5S3 board: findings before the port

Status: **not started.** This records what was found on 2026-12-25 when checking whether an ESP32-S31-WROOM-1 can replace
the ESP32-S3-WROOM-1 on the T5S3 PRO/Lite. It comes from source code and Espressif's KiCad library. Nothing has been
built for the S31 or tested on hardware, and the module datasheet still has to be checked.

General chip differences, the full pad table and sources:
[esp32-s3-to-s31.md](../tools/esp32-agent-kit/skills/esp32-target-port/references/esp32-s3-to-s31.md).

## Summary

The edge pads have the same geometry, and ground, 3V3, EN, UART0, USB Serial/JTAG and the BOOT
button land on matching pads. Every other signal gets a new GPIO number. Three problems need a decision first.

### 1. The board cannot wake from deep sleep as wired

The S31 can only wake from deep sleep by pin on GPIO0-7. Those come out on pads 4-11, and this board uses all eight for
the display bus (`EP_D0`-`EP_D6` and `EP_CKH`). The BOOT/power button lands on GPIO61 and touch interrupt on GPIO20, and
neither can wake the chip.

It would also fail silently: `lib/hal/HalGPIO.cpp:216` ignores the result of `esp_sleep_enable_ext1_wakeup`. The S31
rejects those pins, the firmware sleeps anyway, and only a reset or power cycle brings it back.

Options:

- **Rework the board:** move one display line to a spare pad (28-30 look unused, check the schematic) and wire the
  button to the freed GPIO0-7 pad.
- **Power off through the BQ25896** instead of deep sleep. The board already reports `hasHardPowerOff`. This loses touch wake.
- **Light sleep**, which any GPIO can end. It draws more current, so measure it.

### 2. The display driver does not support the S31

M5GFX compiles `Panel_EPD` only for `CONFIG_IDF_TARGET_ESP32S3`, still true in the latest release, 0.3.2 (this project
pins 0.2.20). The S31 has the i80 LCD peripheral the driver relies on, so porting it looks possible, but it is real work.

### 3. The framework has to move two major versions

This project uses Arduino 2.0.17 on ESP-IDF 4.4. The S31 needs Arduino 4.0.0 on ESP-IDF 6.1, through the pioarduino
platform (61.04.00 or later). Do that upgrade on the existing S3 board first, as a separate change.

## Net map

Generated from `lib/Board_T5S3/pin.hpp` and Espressif's KiCad symbols. **Not yet checked against the board schematic.**

| Net | S3 GPIO | Pad | S31 GPIO | Can wake | Note |
| --- | --- | --- | --- | --- | --- |
| `EP_D0` | 5 | 5 | 3 | yes |  |
| `EP_D1` | 6 | 6 | 4 | yes |  |
| `EP_D2` | 7 | 7 | 5 | yes |  |
| `EP_D3` | 15 | 8 | 0 | yes |  |
| `EP_D4` | 16 | 9 | 1 | yes |  |
| `EP_D5` | 17 | 10 | 6 | yes |  |
| `EP_D6` | 18 | 11 | 7 | yes |  |
| `EP_D7` | 8 | 12 | 35 | no |  |
| `EP_CKH` | 4 | 4 | 2 | yes |  |
| `EP_CKV` | 48 | 25 | 40 | no |  |
| `EP_STH` | 41 | 34 | 54 | no |  |
| `EP_LEH` | 42 | 35 | 55 | no |  |
| `EP_STV` | 45 | 26 | 60 | no | strapping: must be high to enter download mode with BOOT held |
| `T5S3_SDA` | 39 | 32 | 46 | no | shared I2C bus |
| `T5S3_SCL` | 40 | 33 | 47 | no | shared I2C bus |
| `T5S3_PCA9535_INT` | 38 | 31 | 45 | no |  |
| `T5S3_TOUCH_INT` | 3 | 15 | 20 | no | **cannot wake** |
| `T5S3_TOUCH_RST` | 9 | 17 | 22 | no |  |
| `T5S3_RTC_IRQ` | 2 | 38 | 56 | no |  |
| `T5S3_SPI_SCLK` | 14 | 22 | 37 | no | SD and LoRa |
| `T5S3_SPI_MISO` | 21 | 23 | 38 | no | SD and LoRa |
| `T5S3_SPI_MOSI` | 13 | 21 | 36 | no | SD and LoRa. KiCad marks this pin with an unexplained asterisk: check the datasheet |
| `T5S3_SD_CS` | 12 | 20 | 25 | no |  |
| `T5S3_BL_EN` | 11 | 19 | 24 | no |  |
| `T5S3_BOOT_BTN` | 0 | 27 | 61 | no | **cannot wake.** Strapping: download mode when low |
| `T5S3_LORA_CS` | 46 | 16 | 21 | no |  |
| `T5S3_LORA_IRQ` | 10 | 18 | 23 | no |  |
| `T5S3_LORA_RST` | 1 | 39 | 57 | no |  |
| `T5S3_LORA_BUSY` | 47 | 24 | 39 | no |  |
| `T5S3_GPS_RXD` | 44 | 36 | 59 | no | UART0 on both chips |
| `T5S3_GPS_TXD` | 43 | 37 | 58 | no | UART0 on both chips |

The S31 also has pads 42-61 under the module. Check that the board has no exposed copper there.

## Code that has to change

| Where | Why |
| --- | --- |
| `platformio.ini:11` | platform upgrade, new S31 environment |
| `lib/Board_T5S3/pin.hpp` | new pin table, in its own board library |
| `lib/Board_T5S3/BoardT5S3.cpp:239` | `ledcSetup` / `ledcAttachPin` were removed in Arduino 3 |
| `lib/I2CMasterCompat/` | imitates `driver/i2c_master.h`, which is a real header in ESP-IDF 5 and later |
| `lib/hal/HalGPIO.cpp:212` | wake sources, see problem 1 |
| `lib/hal/HalSystem.cpp:47` | crash stack capture is written for RISC-V but enabled only for the ESP32-C3 |
| `src/network/FirmwareFlasher.cpp:159` | `mbedtls_sha256_*`: Mbed TLS 4 replaces it with PSA Crypto |
| `platformio.ini` `--wrap` flags | they wrap internal ESP-IDF functions; check that each still exists |
| `scripts/merge_firmware.py` | uses PlatformIO build internals; check on pioarduino. The S31 bootloader is at `0x2000` |

## Suggested order

1. Decide problem 1, and check the schematic and the module datasheet.
2. Move the S3 targets to Arduino 4 / ESP-IDF 6.1 and pass the hardware checklist again.
3. Port the display driver, first on an ESP32-S31 development board.
4. Add a `t5s31` environment with its own board ID, beside the existing two.
5. Bring the board up step by step with the `esp32-target-port` skill.
