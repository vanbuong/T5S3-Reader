"""
PlatformIO pre-build script: port the pinned LilyGo-EPD47 driver to ESP-IDF 6 and the ESP32-S31.

Only the ESP-IDF 6 environments run this. The shipping ESP32-S3 build uses the driver unmodified.

What it changes, and why:
  - ESP32-S31 pin map: the same module pads, with the new module's GPIO numbers.
  - GPIO writes went through GPIO.out_w1ts, which only reaches GPIO0-31. The S31 needs GPIO36, 47 and 61.
  - Delays counted Xtensa cycles at 240 MHz. They now use a microsecond delay that works on any core and clock.
  - ESP_IDF_VERSION_MAJOR was tested without including its header, which silently selected the ESP-IDF 4 code.
  - pulse_ckv_ticks() no longer waited for the previous pulse: rmt_transmit() only queues, and it was handed the address
    of a local variable. Rows could be latched before their gate pulse, and a queued pulse could read freed stack.
  - The line buffer was refilled while DMA was still sending it. There are two again, as the driver's API describes.
  - Headers and register code for the old I2S path, which ESP-IDF 6 removed and the driver no longer uses.

Applied idempotently. The build stops if the library no longer matches, because a half-applied patch would still compile.
"""

import os

Import("env")  # noqa: F821  # type: ignore[name-defined]

MARKER = "/* CrossPoint patch: ESP-IDF 6 and ESP32-S31 */\n"

PATCHES = {
    "ed047tc1.h": [
        ("#include <driver/gpio.h>\n", "#include <driver/gpio.h>\n#include <esp_idf_version.h>\n"),
        (
            '#else\n    #error "Unknown SOC"\n#endif\n',
            """#elif CONFIG_IDF_TARGET_ESP32S31

/* Same nets and module pads as the ESP32-S3 above. */
/* Config Register Control */
#define CFG_DATA GPIO_NUM_36
#define CFG_CLK GPIO_NUM_25
#define CFG_STR GPIO_NUM_61

/* Control Lines */
#define CKV GPIO_NUM_45
#define STH GPIO_NUM_47

/* Edges */
#define CKH GPIO_NUM_54

/* Data Lines */
#define D7 GPIO_NUM_5
#define D6 GPIO_NUM_4
#define D5 GPIO_NUM_3
#define D4 GPIO_NUM_2
#define D3 GPIO_NUM_20
#define D2 GPIO_NUM_56
#define D1 GPIO_NUM_57
#define D0 GPIO_NUM_35

#else
    #error "Unknown SOC"
#endif
""",
        ),
    ],
    "ed047tc1.c": [
        (
            "#include <xtensa/core-macros.h>\n",
            "#include <esp_cpu.h>\n#include <esp_rom_sys.h>\n#include <hal/gpio_ll.h>\n",
        ),
        ("    GPIO.out_w1ts = (1 << gpio_num);\n", "    gpio_ll_set_level(&GPIO, gpio_num, 1);\n"),
        ("    GPIO.out_w1tc = (1 << gpio_num);\n", "    gpio_ll_set_level(&GPIO, gpio_num, 0);\n"),
        (
            "inline static void IRAM_ATTR push_cfg_bit(bool bit)\n{\n    fast_gpio_set_lo(CFG_CLK);\n",
            """/* The 74HCT4094 runs from 3.3 V, below its rated supply, so give the faster S31 core explicit setup and hold time. */
inline static void IRAM_ATTR cfg_settle(void)
{
#if CONFIG_IDF_TARGET_ESP32S31
    const uint32_t start = esp_cpu_get_cycle_count();
    while (esp_cpu_get_cycle_count() - start < 16) ;  /* 50 ns at 320 MHz */
#endif
}

inline static void IRAM_ATTR push_cfg_bit(bool bit)
{
    cfg_settle();
    fast_gpio_set_lo(CFG_CLK);
""",
        ),
        (
            "        fast_gpio_set_lo(CFG_DATA);\n    }\n    fast_gpio_set_hi(CFG_CLK);\n",
            "        fast_gpio_set_lo(CFG_DATA);\n    }\n    cfg_settle();\n    fast_gpio_set_hi(CFG_CLK);\n",
        ),
        (
            "    push_cfg_bit(cfg->ep_latch_enable);\n\n    fast_gpio_set_hi(CFG_STR);\n",
            "    push_cfg_bit(cfg->ep_latch_enable);\n\n    cfg_settle();\n    fast_gpio_set_hi(CFG_STR);\n    cfg_settle();\n",
        ),
        (
            "    volatile uint64_t counts = XTHAL_GET_CCOUNT() + cycles;\n    while (XTHAL_GET_CCOUNT() < counts) ;\n",
            "    esp_rom_delay_us((cycles + 239) / 240);  /* callers pass cycles at 240 MHz */\n",
        ),
        (
            "void  epd_switch_buffer()\n{\n    i2s_switch_buffer();\n",
            "void  epd_switch_buffer()\n{\n    while (i2s_is_busy()) ;\n    i2s_switch_buffer();\n",
        ),
    ],
    "epd_driver.c": [("#include <xtensa/core-macros.h>\n", "")],
    "rmt_pulse.h": [("#include <driver/gpio.h>\n", "#include <driver/gpio.h>\n#include <esp_idf_version.h>\n")],
    "rmt_pulse.c": [
        (
            "    rmt_transmit(rmt_chan, copy_encoder, &symbol, sizeof(symbol), &tx_config);\n",
            """    /* Wait for the previous pulse, as documented in rmt_pulse.h. An idle channel also encodes `symbol` before
       rmt_transmit() returns, so its address does not outlive this call. */
    rmt_tx_wait_all_done(rmt_chan, portMAX_DELAY);
    rmt_transmit(rmt_chan, copy_encoder, &symbol, sizeof(symbol), &tx_config);
""",
        ),
    ],
    "i2s_data_bus.h": [("#include <driver/gpio.h>\n", "#include <driver/gpio.h>\n#include <esp_idf_version.h>\n")],
    "i2s_data_bus.c": [
        (
            """#include <driver/periph_ctrl.h>
#include <esp_heap_caps.h>
#include <rom/lldesc.h>
#include <soc/i2s_reg.h>
#include <soc/i2s_struct.h>
#include <soc/rtc.h>
""",
            "#include <esp_heap_caps.h>\n#include <esp_intr_alloc.h>\n",
        ),
        ("    volatile lldesc_t *dma_desc_a;\n    volatile lldesc_t *dma_desc_b;\n", "    void *dma_desc_a;\n    void *dma_desc_b;\n"),
        (
            "static uint8_t buffer[(960 + 32) / 4] = { 0 };\n",
            """#define LINE_BYTES ((960 + 32) / 4)
/* One is filled while DMA sends the other. Whole cache lines, because the S31 caches internal RAM. */
static uint8_t line_buffers[2][(LINE_BYTES + 63) & ~63] __attribute__((aligned(64)));
static int32_t fill_buffer = 0;
""",
        ),
        ("    return buffer;\n", "    return line_buffers[fill_buffer];\n"),
        (
            "void IRAM_ATTR i2s_switch_buffer()\n{\n}\n",
            "void IRAM_ATTR i2s_switch_buffer()\n{\n    fill_buffer = !fill_buffer;\n}\n",
        ),
        (
            "    esp_lcd_panel_io_tx_color(io_handle, 0, buffer, (960 + 32) / 4);\n",
            "    esp_lcd_panel_io_tx_color(io_handle, 0, line_buffers[fill_buffer], LINE_BYTES);\n",
        ),
        ("    periph_module_disable(PERIPH_I2S1_MODULE);\n", ""),
    ],
    # Not used by this project, but PlatformIO compiles every file of the library.
    "libjpeg/libjpeg.c": [
        (
            '#include "esp32s3/rom/tjpgd.h" \n',
            """#if CONFIG_IDF_TARGET_ESP32S31
#include "esp32s31/rom/tjpgd.h"
#else
#include "esp32s3/rom/tjpgd.h"
#endif
""",
        ),
    ],
}


def fail(message):
    print("ERROR [patch_lilygo_epd47.py]: " + message)
    env.Exit(1)  # noqa: F821  # type: ignore[name-defined]


def patch_library(src_dir):
    pending = {}
    for name, replacements in PATCHES.items():
        path = os.path.join(src_dir, name)
        with open(path, "r", encoding="utf-8", newline="") as f:
            content = f.read()
        if content.startswith(MARKER):
            continue
        # The vendor files mix line endings, so match on LF.
        content = content.replace("\r\n", "\n")
        for old, new in replacements:
            if content.count(old) != 1:
                fail("%s does not match the pinned version near: %r" % (name, old[:70]))
                return
            content = content.replace(old, new)
        pending[path] = MARKER + content

    # Write only after every file matched.
    for path, content in pending.items():
        with open(path, "w", encoding="utf-8", newline="\n") as f:
            f.write(content)
        print("Patched LilyGo-EPD47: " + os.path.relpath(path, src_dir))


library_src = os.path.join(env.subst("$PROJECT_LIBDEPS_DIR"), env["PIOENV"], "LilyGo-EPD47", "src")  # noqa: F821
if os.path.isdir(library_src):
    patch_library(library_src)
else:
    fail("library not found: " + library_src)
