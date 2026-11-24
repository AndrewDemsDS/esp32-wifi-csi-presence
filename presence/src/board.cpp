// Copied from the Lab 5 LabSupport.cpp: beginBoard() and screen().
// Removed: radio pins, SPI.begin for the radio, and the error screens that mention LoRa.
#include "board.h"
#include <Wire.h>
#include <U8g2lib.h>
#define XPOWERS_CHIP_AXP2101
#include <XPowersLib.h>

static XPowersPMU pmu;
static U8G2_SH1106_128X64_NONAME_F_HW_I2C oled(U8G2_R0, U8X8_PIN_NONE, 18, 17);
static bool displayReady = false;

static bool probe(uint8_t addr) {
  Wire.beginTransmission(addr);
  return Wire.endTransmission() == 0;
}

// Six rows, 21 characters per row, on the 128 x 64 display.
void screen(const String& a, const String& b, const String& c,
            const String& d, const String& e, const String& f) {
  if (!displayReady) return;
  const String rows[] = {a, b, c, d, e, f};
  oled.clearBuffer();
  oled.setFont(u8g2_font_6x10_tf);
  for (uint8_t i = 0; i < 6; ++i) oled.drawStr(0, 10 + i * 10, rows[i].substring(0, 21).c_str());
  oled.sendBuffer();
}

void beginBoard() {
  Serial.begin(115200);
  const uint32_t start = millis();
  while (!Serial && uint32_t(millis() - start) < 2000) delay(10);
  // PMU has its own I2C bus. Never alter DC1, which powers the ESP32.
  if (!pmu.begin(Wire1, AXP2101_SLAVE_ADDRESS, 42, 41)) {
    Serial.println("ERROR PMU not found");
    while (true) delay(20);
  }
  pmu.setALDO1Voltage(3300);  // display, BME280 and magnetometer rail
  pmu.enableALDO1();
  delay(100);
  Wire.begin(17, 18);
  Wire.setClock(100000);
  // On one board revision the magnetometer uses 0x3C and the OLED 0x3D. Prefer 0x3D.
  uint8_t address = 0;
  if (probe(0x3D)) address = 0x3D;
  else if (probe(0x3C)) address = 0x3C;
  if (!address) {
    Serial.println("ERROR OLED not found at 0x3C/0x3D");
    while (true) delay(20);
  }
  oled.setI2CAddress(address << 1);  // U8g2 expects the shifted address
  // NEW: 400 kHz instead of the 100 kHz in Lab 5 (same call, only the number changes).
  // Why: sending the full screen at 100 kHz takes about 90 ms, so loop() misses 1 to 2 CSI
  // frames (one arrives every 50 ms) at each redraw. 400 kHz is about 4 times faster.
  // Where from: U8g2 reference for setBusClock(). 400 kHz is I2C fast mode, which the SH1106
  // display and the other chips on this bus support.
  oled.setBusClock(400000);
  Wire.end();                        // U8g2 sets up the pins itself, release the probe bus first
  oled.begin();
  oled.setPowerSave(0);
  displayReady = true;
}
