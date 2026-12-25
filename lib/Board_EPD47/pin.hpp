#pragma once

#include <Arduino.h>

#define EPD47_WIDTH 960
#define EPD47_HEIGHT 540
#define EPD47_LOGICAL_WIDTH 540
#define EPD47_LOGICAL_HEIGHT 960

#define EPD47_I2C_FREQ 400000

#if defined(BOARD_LILYGO_EPD47_S31)
// ESP32-S31-WROOM-1 fitted in place of the ESP32-S3-WROOM-1: same module pads, different GPIO numbers.
// Net map and the hardware changes this needs: docs/ESP32S31_PORT_NOTES.md
#define EPD47_I2C_SDA 7
#define EPD47_I2C_SCL 6

#define EPD47_TOUCH_INT 39
#define EPD47_BUTTON 38

#define EPD47_SD_MISO 1
#define EPD47_SD_MOSI 0
#define EPD47_SD_SCLK 24
#define EPD47_SD_CS 55

// The button's own pad (GPIO38) cannot wake the S31 from deep sleep; only GPIO0-7 can, and all eight are in use.
// The button therefore also pulls SD MOSI low through 1 kOhm and a Schottky diode (hardware change 1).
#define EPD47_POWER_WAKE EPD47_SD_MOSI

// Module pad 29, wired to the divider because the original pad (GPIO37) has no ADC (hardware change 2).
// The S31 ADC stops at about 2.0 V, so the lower resistor drops from 100k to 82k: 4.2 V reads as 1.89 V.
#define EPD47_BATTERY_ADC 43
#define EPD47_BATTERY_DIVIDER_TOP_KOHM 100
#define EPD47_BATTERY_DIVIDER_BOTTOM_KOHM 82
#else
#define EPD47_I2C_SDA 18
#define EPD47_I2C_SCL 17

#define EPD47_TOUCH_INT 47
#define EPD47_BUTTON 21
#define EPD47_POWER_WAKE EPD47_BUTTON

#define EPD47_SD_MISO 16
#define EPD47_SD_MOSI 15
#define EPD47_SD_SCLK 11
#define EPD47_SD_CS 42

#define EPD47_BATTERY_ADC 14
#define EPD47_BATTERY_DIVIDER_TOP_KOHM 100
#define EPD47_BATTERY_DIVIDER_BOTTOM_KOHM 100
#endif

namespace BoardEPD47Pins {
static constexpr uint16_t DisplayWidth = EPD47_WIDTH;
static constexpr uint16_t DisplayHeight = EPD47_HEIGHT;
static constexpr uint16_t LogicalWidth = EPD47_LOGICAL_WIDTH;
static constexpr uint16_t LogicalHeight = EPD47_LOGICAL_HEIGHT;

static constexpr uint8_t I2cSda = EPD47_I2C_SDA;
static constexpr uint8_t I2cScl = EPD47_I2C_SCL;
static constexpr uint32_t I2cFreq = EPD47_I2C_FREQ;
static constexpr uint8_t RtcAddress = 0x51;

static constexpr uint8_t SdCs = EPD47_SD_CS;
static constexpr uint8_t PowerButton = EPD47_BUTTON;
static constexpr uint8_t PowerWake = EPD47_POWER_WAKE;
static constexpr uint8_t TouchInterrupt = EPD47_TOUCH_INT;
}  // namespace BoardEPD47Pins
