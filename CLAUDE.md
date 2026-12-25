# T5S3 / EPD47 Reader

E-reader firmware (C++20, Arduino, PlatformIO) for two LilyGo 4.7" e-paper boards. Adapted from CrossPoint Reader.
The EPD47 also builds for an ESP32-S31-WROOM-1 fitted in place of its S3 module. It is untested on hardware: read
`docs/ESP32S31_PORT_NOTES.md` before working on it.

## Commands

```bash
pio run -e t5s3-pro               # build T5S3
pio run -e lilygo-epd47-s3        # build EPD47
pio run -e t5s3-pro -t upload     # flash (needs the board)
python3 scripts/debugging_monitor.py   # serial monitor

bash test/run_streaming_json_parser_test.sh     # host tests: need only a C++ compiler
bash test/run_release_json_parser_test.sh
bash test/run_differential_rounding_test.sh

./bin/clang-format-fix            # needs clang-format 21
```

Always name the environment. `pio run` builds `t5s3-pro`, but the environment called `default` is an alias for the EPD47.

## Targets

| Environment | Board macro | Display backend | Platform |
| --- | --- | --- | --- |
| `t5s3-pro` | `BOARD_T5S3_PRO` | M5GFX, `lib/hal/HalDisplay.cpp` | `espressif32@6.13.0` = Arduino 2.0.17, ESP-IDF 4.4 |
| `lilygo-epd47-s3` | `BOARD_LILYGO_EPD47_S3` | LilyGo driver (GPL-3.0), `lib/hal/HalDisplayEPD47.cpp` | same |

Both have an ESP32-S3, 16 MB flash and 8 MB octal PSRAM. A shared change must build for both.

Two more EPD47 environments use pioarduino 61.04.00 (Arduino 4.0.0, ESP-IDF 6.1.1) and need PlatformIO Core 6.2.0 or later:

- `lilygo-epd47-s3-idf6`: the same S3 board on the new framework.
- `lilygo-epd47-s31`: the ESP32-S31 module, `BOARD_LILYGO_EPD47_S31`.

Both patch the LilyGo driver at build time with `scripts/patch_lilygo_epd47.py`. Code shared with the shipping targets
must keep compiling on both frameworks.

## Layout

- `src/activities/`: screens, run by `ActivityManager` with one shared render task. See `docs/activity-manager.md`.
- `lib/hal/`: hardware abstraction. Application code calls `Hal*` classes, not drivers.
- `lib/Board/Board.h`: compile-time facade. `Board::` resolves to `BoardT5S3` or `BoardEPD47`. Pins are in each board's `pin.hpp`.
- `lib/Board/BoardCapabilities.h`: what a board can do. Check a capability instead of the board macro.
- `lib/Epub`, `lib/Txt`, `lib/Xtc`: readers. Cache formats are versioned in `docs/file-formats.md`; bump the version when a layout changes.

## Conventions

- Log with `LOG_ERR` / `LOG_INF` / `LOG_DBG` from `Logging.h`, not `Serial`.
- User-visible text goes through `tr(STR_...)`. Edit `lib/I18n/translations/*.yaml`; the C++ files are generated.
- Never edit generated files: `*.generated.h`, `lib/I18n/I18nKeys.h`, `lib/I18n/I18nStrings.*`, `lib/Epub/Epub/hyphenation/generated/`.
- No exceptions (`-fno-exceptions`). Log the error and return `false`.
- Free in `onExit()` whatever `onEnter()` allocated.
- Every image embeds a `CROSSPOINT_BOARD_ID` marker that OTA and SD updates check. A new board needs its own ID,
  and no ID may start with another board's ID, because the check is a substring search.

## Outdated documents

`.skills/SKILL.md`, `SCOPE.md` and `GOVERNANCE.md` come from upstream CrossPoint and describe the Xteink X4 (ESP32-C3, no
PSRAM, 800x480). Ignore their hardware, memory and SDK statements.

## Agent setup

`.claude/` is installed by `tools/esp32-agent-kit/install.py`. To change the ESP32 rule or the porting skill, edit them in
`tools/esp32-agent-kit/` and re-run `python3 tools/esp32-agent-kit/install.py .`
