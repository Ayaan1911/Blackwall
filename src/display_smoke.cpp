// Adapted from Ayaan1911/ESP32-RFID-Attendance-System display_manager.cpp.
// Copyright (c) 2026 Ayaan. MIT; full notice in LICENSES/attendance-MIT.txt.
#include "display_smoke.h"

#ifdef BW_OLED
#include <Arduino.h>
#include <Wire.h>
#include <Adafruit_GFX.h>
#include <Adafruit_SSD1306.h>
#ifdef BW_SPECTRE
#include "spectre.h"
#endif

// shortcut: 128x64 at 0x3c is provisional; change after module verification.
constexpr uint8_t kAddress = 0x3c;
static Adafruit_SSD1306 display(128, 64, &Wire, -1);

bool beginDisplay() {
    Wire.beginTransmission(kAddress);
    if (Wire.endTransmission() != 0) {
        Serial.println("[OLED] No ACK at 0x3c; serial continues");
        return false;
    }
    // Wire is already configured by main; no reset pin is connected.
    if (!display.begin(SSD1306_SWITCHCAPVCC, kAddress, false, false)) {
        Serial.println("[OLED] Buffer/init failed; serial continues");
        return false;
    }
    display.clearDisplay();
    display.setTextColor(SSD1306_WHITE);
    display.setTextSize(1);
    Serial.println("[OLED] Commands sent; confirm readable pixels visually");
    return true;
}

void renderDisplay(uint32_t seconds, uint32_t freeHeap) {
    display.clearDisplay();
#ifdef BW_SPECTRE
    char lines[4][22];
    spectreDisplayLines(lines);
    display.setCursor(0, 0);
    display.println("BLACKWALL SPECTRE");
    for (uint8_t row = 0; row < 4; ++row) {
        display.setCursor(0, 11 + row * 10);
        display.println(lines[row]);
    }
    display.setCursor(0, 54);
    display.print("Up ");
    display.print(seconds);
#else
    display.setCursor(0, 4);
    display.println("BLACKWALL");
    display.setCursor(0, 24);
    display.print("CORE up: ");
    display.print(seconds);
    display.println("s");
    display.setCursor(0, 44);
    display.print("Heap: ");
    display.println(freeHeap);
#endif
    display.display();
}
#endif
