# ESP32-S3 to ESP32-S31

Checked on 2026-12-25 against ESP-IDF master (`be3962c`), `espressif/kicad-libraries` (`d5b68fd`),
`espressif/esptool` (`0c7cc45`) and pioarduino 61.04.00. The module datasheet was not reachable, so confirm anything
marked **[datasheet]** there before committing to hardware:
<https://documentation.espressif.com/esp32-s31-wroom-1_wroom-1u_datasheet_en.html>

## Chip differences

| | ESP32-S3 | ESP32-S31 | Source |
| --- | --- | --- | --- |
| CPU | 2x Xtensa LX7, 240 MHz | 2x RISC-V, 320 MHz, FPU and SIMD | pioarduino board file, `soc_caps.h` |
| Internal SRAM | 512 KB | 512 KB, IRAM and DRAM share one address range | `soc.h` |
| PSRAM | quad or octal | octal only, 200 MHz default (250 MHz option) | `esp_psram/esp32s31/Kconfig.spiram` |
| GPIO | 0-21, 26-48 | 0-61 except 29 and 41 | `soc_caps.h` |
| **LP/RTC GPIO** | **0-21** | **0-7 only** | `soc_caps.h`, `rtc_io_channel.h` |
| **Deep-sleep wake by pin** | EXT0 and EXT1 on GPIO0-21 | **EXT1 on GPIO0-7 only, no EXT0** | `soc_caps.h`, `esp_sleep/sleep_modes.c` |
| ADC | GPIO1-20, up to about 3.1 V | GPIO42-57, one fixed range up to about 2.0 V: check every divider | `adc_channel.h`, `esp32-hal-adc.c` |
| Boot strapping | GPIO0 low, GPIO46 low or floating | GPIO61 low **and GPIO60 high** | esptool boot-mode docs |
| USB Serial/JTAG | D- 19, D+ 20 | D- 33, D+ 34 | ESP-IDF JTAG docs |
| USB OTG | on GPIO19/20 | separate USB_DM/USB_DP pads | KiCad symbol |
| Flash pins | GPIO26-32 (33-37 with octal) | GPIO26-32 | ESP-IDF GPIO docs |
| Bootloader offset | 0x0 | **0x2000** | esptool |
| Radio | Wi-Fi 4, BLE 5 | Wi-Fi 6, BLE 5.4, Bluetooth Classic, 802.15.4 | KiCad symbol, `soc_caps.h` |

## Module: WROOM-1 to WROOM-1

- The 40 edge pads have the same size, pitch and position relative to each other in Espressif's KiCad footprints.
  Pads 1, 40 and 41 (GND), 2 (3V3) and 3 (EN) carry the same signals. So do pads 36/37 (UART0) and 13/14 (USB Serial/JTAG).
- **Every other pad is a different GPIO number.** An S3 pin table must never be reused.
- The S31 adds pads 42-61 *under* the module (GPIO8-19, GPIO48-53, USB_DM, USB_DP). Make sure an existing board has no
  exposed copper or open vias there.
- LP-capable GPIO0-7 come out on pads 4-11 only.
- KiCad marks GPIO36 (pad 21) with an asterisk and no explanation. **[datasheet]**
- Also check: memory variants, supply current, antenna keep-out, module outline and regulatory approval. **[datasheet]**

| Pad | S3 | S31 | | Pad | S3 | S31 |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | GND | GND | | 21 | GPIO13 | GPIO36\* |
| 2 | 3V3 | 3V3 | | 22 | GPIO14 | GPIO37 |
| 3 | EN | EN | | 23 | GPIO21 | GPIO38 |
| 4 | GPIO4 | GPIO2 | | 24 | GPIO47 | GPIO39 |
| 5 | GPIO5 | GPIO3 | | 25 | GPIO48 | GPIO40 |
| 6 | GPIO6 | GPIO4 | | 26 | GPIO45 | GPIO60 (strap) |
| 7 | GPIO7 | GPIO5 | | 27 | GPIO0 (BOOT) | GPIO61 (BOOT strap) |
| 8 | GPIO15 | GPIO0 | | 28 | GPIO35 | GPIO42 |
| 9 | GPIO16 | GPIO1 | | 29 | GPIO36 | GPIO43 |
| 10 | GPIO17 | GPIO6 | | 30 | GPIO37 | GPIO44 |
| 11 | GPIO18 | GPIO7 | | 31 | GPIO38 | GPIO45 |
| 12 | GPIO8 | GPIO35 | | 32 | GPIO39 | GPIO46 |
| 13 | GPIO19 (USB D-) | GPIO33 (USB D-) | | 33 | GPIO40 | GPIO47 |
| 14 | GPIO20 (USB D+) | GPIO34 (USB D+) | | 34 | GPIO41 | GPIO54 |
| 15 | GPIO3 | GPIO20 | | 35 | GPIO42 | GPIO55 |
| 16 | GPIO46 | GPIO21 | | 36 | GPIO44 (U0RXD) | GPIO59 (U0RXD) |
| 17 | GPIO9 | GPIO22 | | 37 | GPIO43 (U0TXD) | GPIO58 (U0TXD) |
| 18 | GPIO10 | GPIO23 | | 38 | GPIO2 | GPIO56 |
| 19 | GPIO11 | GPIO24 | | 39 | GPIO1 | GPIO57 |
| 20 | GPIO12 | GPIO25 | | 40 | GND | GND |

## Toolchain

- Arduino-ESP32 supports the S31 from **4.0.0** (ESP-IDF 6.1.1). ESP-IDF projects need 6.1 or later.
- PlatformIO: use the **pioarduino** platform, 61.04.00 or later (`board = esp32-s31-coreboard-1`). The official
  `platformio/espressif32` platform had no S31 support at 9.0.0.
- `espressif32@6.x` means Arduino 2.0.17 on ESP-IDF 4.4. Coming from there, two major Arduino versions and two major
  ESP-IDF versions change before the chip does.
- pioarduino sets `lib_archive = no`. Two libraries that bundle the same code (zlib, for example) then fail to link with
  "multiple definition". Set `lib_archive = yes`.
- pioarduino compiles C as gnu23, where `bool` is a keyword. Older libraries may need `-std=gnu17`.

## Code that usually breaks

| Old code | Replacement |
| --- | --- |
| `ledcSetup` + `ledcAttachPin` (Arduino 2) | `ledcAttach` / `ledcAttachChannel`; `ledcWrite` takes the pin |
| `driver/adc.h`, `driver/timer.h`, `driver/i2s.h`, `driver/mcpwm.h`, legacy PCNT (removed in IDF 6.0) | `esp_adc/*`, `driver/gptimer.h`, `driver/i2s_std.h`, `driver/mcpwm_prelude.h`, `driver/pulse_cnt.h` |
| `driver/i2c.h` (end of life in 6.0, removed in 7.0) | `driver/i2c_master.h`. Mixing both drivers in one image aborts at boot |
| `mbedtls_sha256_*` and other legacy crypto (Mbed TLS 4) | PSA Crypto (`psa_hash_*`) |
| `esp_deep_sleep_enable_gpio_wakeup` (removed in 6.0) | on the S31, `esp_sleep_enable_ext1_wakeup_io` |
| `esp_sleep_get_wakeup_cause` (deprecated) | `esp_sleep_get_wakeup_causes`, which returns a bitmap |
| `1UL << gpio` | `1ULL << gpio`, since GPIO numbers go up to 61 |
| `GPIO.out_w1ts = 1 << gpio` (reaches GPIO0-31 only) | `gpio_ll_set_level`, or `gpio_set_level` |
| A wake pin reused for a peripheral | after an EXT1 wake, `rtc_gpio_hold_dis` and `rtc_gpio_deinit` first: the pad stays held |
| `#if ESP_IDF_VERSION_MAJOR >= 5` without `#include <esp_idf_version.h>` | include it. The test is silently false otherwise |
| `RequestHandler` overrides taking `String` (Arduino 2 WebServer) | `const String&`, and override the overloads that take `WebServer&` |
| Xtensa assembly, `xt_*` / `xthal_*`, S3 `ee.*` SIMD | portable C++, or a RISC-V version |
| Hand-written backtrace walking | split by `__XTENSA__` / `__riscv` |
