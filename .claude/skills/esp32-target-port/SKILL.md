---
name: esp32-target-port
description: Port firmware to a different ESP32 chip or module, or add one as a second target. Use when adding support for an ESP32 variant (ESP32-S31, C6, P4 and so on), replacing a module on an existing board, or judging whether a chip swap is feasible.
---

# Porting to another ESP32 target

Most failed ports change the framework, the chip and the board at once, so nobody can tell which one broke it. Change
one at a time, and settle the questions that can kill the port before writing code.

For ESP32-S3 to ESP32-S31, read [references/esp32-s3-to-s31.md](references/esp32-s3-to-s31.md) first.

## 1. Feasibility: look for blockers

Answer each with a source. Any "no" goes to the user before you continue.

- **Framework:** does a *released* version of the project's framework support the target? Check ESP-IDF, Arduino-ESP32,
  and the PlatformIO platform separately, because they gain support at different times.
- **Libraries:** search every dependency for the target. Look for `CONFIG_IDF_TARGET_*` guards, Xtensa assembly, and
  direct register access. A library that compiles to nothing on the new chip still builds.
- **Pads:** if a module is being replaced on an existing board, compare the modules **pad by pad**, never by GPIO number.
  Use the datasheet, or the symbols and footprints in `espressif/kicad-libraries`.
- **Wake pins:** list each deep-sleep wake source and check that its new GPIO is LP/RTC-capable.

## 2. Net map

Write one table in the project docs, with a row for every net on the board:

`net | old GPIO | module pad | new GPIO | LP/RTC | strapping | ADC | conflict`

Done when no row is blank. **HARDWARE GATE:** a person checks it against the schematic before anything is flashed.

## 3. Capability diff

Compare what the hardware offers, then search the project for everything that disappeared:

```bash
caps() { grep -oE '^#define SOC_[A-Z0-9_]+ +\S+' "$IDF_PATH/components/soc/$1/include/soc/soc_caps.h" | tr -s ' ' | sort; }
diff <(caps esp32s3) <(caps esp32s31)
```

Newer ESP-IDF versions keep some capabilities in `components/esp_hal_*/<target>/`, so search there as well.

## 4. Upgrade the framework on the OLD chip

If the new target needs a newer framework, move the existing, working target to it first and ship that as its own
change. Work through the migration guide for each major version crossed. Done when the old board passes its hardware
checklist again on the new framework.

## 5. Add the target beside the old one

- A new build environment, board definition and pin file. The old target keeps building in CI.
- Keep chip differences in the board or HAL layer. If application code needs an `#if` on the chip, the interface is
  missing a capability flag.
- Give the new firmware its own name and board ID, so that OTA cannot install it on the wrong hardware. Read how the
  *already shipped* firmware compares IDs: with a prefix or substring match, `board-s3` also accepts `board-s31`.

## 6. Bring-up on hardware

One subsystem at a time, each a **HARDWARE GATE** with its expected log line. Go on only when the current step passes:

1. Boot log and console, reset reason, no boot loop
2. Flash size, PSRAM size and a PSRAM read/write test
3. I2C scan finds every expected address
4. Storage mounts and reads
5. Display, then touch or buttons
6. Battery, charger and power paths
7. Deep sleep: measured current, then **each** wake source, and the reset button as the way back
8. Wi-Fi and Bluetooth, then OTA including rollback

The port is finished when both targets build and both hardware checklists are signed off by someone with the boards.
