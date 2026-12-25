# ESP32 firmware rules

These apply to every change in this project. They take precedence over installed skills.

## Ask first, every time

Do not run or script any of these without an explicit go-ahead in this conversation:

- **eFuse writes** (`espefuse burn*`, enabling secure boot or flash encryption). They cannot be undone.
- **`erase_flash` / `erase-flash`**, or writing a bootloader or partition table. They destroy NVS, calibration and user data.
- **Changing partition offsets or sizes.** Devices in the field cannot take that by OTA.

## What "verified" means

Say which level you reached, and never report a higher one:

1. Host test passes.
2. Firmware builds for **every** supported target, not only the one you changed.
3. It boots on the real board (log seen).
4. The feature was observed working on the real board.

A successful build is level 2. If levels 3 and 4 need a person, give them the exact command, the action, and the
expected log line or behaviour, and list the check as pending until they report the result.

## Chip facts come from the source

- Never carry a pin number, wake capability, register, memory size or ADC channel from one ESP32 variant to another.
- Look it up for the exact target and cite where: `components/soc/<target>/include/soc/soc_caps.h` in ESP-IDF, the
  datasheet, the technical reference manual, or the errata. If you cannot find it, say so.
- Before assigning a pin, check: strapping, flash/PSRAM use, USB, LP/RTC (deep-sleep wake), ADC, and what the
  schematic connects to it.
- Branch on capabilities (`SOC_*`) where one exists, and on `CONFIG_IDF_TARGET_*` only for a real chip difference.
  Guard architecture-specific code with `__XTENSA__` / `__riscv`.

## Code rules

- **ISRs:** `IRAM_ATTR`, only `...FromISR` calls, no logging, allocation or blocking. Constants they read need `DRAM_ATTR`.
- **Flash writes suspend the cache.** Anything that may run during NVS, OTA or filesystem writes must not touch flash or PSRAM.
- **DMA buffers:** allocate with `heap_caps_malloc(..., MALLOC_CAP_DMA)`, never on the stack. PSRAM buffers also need
  cache-line alignment and `esp_cache_msync`.
- **Allocations can fail.** Check them. Put large buffers in PSRAM deliberately with `MALLOC_CAP_SPIRAM`.
- **Check every `esp_err_t`**, above all when configuring wake sources: sleeping with a rejected wake source looks like a dead board.
- **Shared state** between tasks, cores or an ISR needs a queue, mutex, critical section or atomic. `volatile` is not enough.
- **Task stacks are in bytes.** Check `uxTaskGetStackHighWaterMark` when you add work to a task.
- **Never log credentials** (Wi-Fi passwords, tokens, keys).

## Which skill to use

| Situation | Skill |
| --- | --- |
| Adding or switching to another ESP32 chip or module | `esp32-target-port` |
| New feature or changed behaviour, before writing code | `brainstorming` |
| Crash, hang, wrong output, or it is slower than before | `diagnosing-bugs` |
| Multi-step change | `writing-plans` |
| Logic that can run on a PC (parsers, state machines, maths) | `tdd` |
| HAL or driver interface, or supporting a second board | `codebase-design` |
| Datasheet, errata or library-support question | `research` |
| Unsettled hardware or design decision | ask the user to run `/grill-with-docs` |
| About to say something works | `verification-before-completion` |

## Adjustments to the installed skills

- **`brainstorming`:** save the design as `docs/plans/YYYY-MM-DD-<topic>-design.md`, next to the plan. For
  `superpowers:writing-plans` use `writing-plans`, and for its "test-first" use `tdd`. Pins, power and memory figures
  need a source here too; list what only the board can answer as a `HARDWARE GATE`. Start its visual companion with
  `SUPERPOWERS_DISABLE_TELEMETRY=1`, or its page loads a logo from the vendor's website.
- **`tdd`:** the seam is the hardware abstraction layer. Test logic above it on the host. Register, timing and
  peripheral code is checked on the board instead, so do not write tests that only assert on a mocked driver.
- **`diagnosing-bugs`:** prefer loops in this order: host test, build, captured serial log, then
  `scripts/hitl-loop.template.sh` with a person at the board. Start a crash from the decoded backtrace and reset
  reason. If another chip or board works, compare against it.
- **`writing-plans`:** save plans in `docs/plans/`. Put every step that needs a board under a `HARDWARE GATE` heading
  with the expected observation, and stop there until a person reports the result. The skill mentions
  `superpowers:subagent-driven-development`, `superpowers:executing-plans` and `superpowers:using-git-worktrees`. They
  are not installed: leave them out of the plan, and once the plan is approved carry it out in the current session.
