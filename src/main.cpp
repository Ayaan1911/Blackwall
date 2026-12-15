#include <Arduino.h>
#include <esp_system.h>
#include <initializer_list>
#include "core_clock.h"

#if !defined(CONFIG_IDF_TARGET_ESP32)
#error BLACKWALL Phase 1 targets classic ESP32 only
#endif

#ifdef BW_I2C
#include <Wire.h>
#endif
#ifdef BW_OLED
#include "display_smoke.h"
static bool displayReady = false;
#endif
#ifdef BW_SPECTRE
#include "spectre.h"
#endif

static uint32_t lastHeartbeat = 0;

void setup() {
    Serial.begin(115200);
    delay(300);
    Serial.println("\nBLACKWALL | Phase 1 smoke | 0.1.0");
    Serial.printf("[CORE] chip=%s rev=%u cores=%u flash_bytes=%u reset=%d\n",
                  ESP.getChipModel(), ESP.getChipRevision(), ESP.getChipCores(),
                  ESP.getFlashChipSize(), int(esp_reset_reason()));
    Serial.println("[CORE] Radios not started; servo/RFID/buzzer not initialized");
#ifdef BW_SPECTRE
    spectreSetup();
#endif
#ifdef BW_I2C
    Wire.begin(21, 22, 100000);
    Wire.setTimeOut(25);
    // Probe only the two expected OLED addresses, once per boot.
    for (uint8_t address : {uint8_t(0x3c), uint8_t(0x3d)}) {
        Wire.beginTransmission(address);
        const uint8_t result = Wire.endTransmission();
        Serial.printf("[I2C] address=0x%02x status=%u (0=ACK)\n", address, result);
    }
#endif
#ifdef BW_OLED
    displayReady = beginDisplay();
#endif
    Serial.println("[CORE] READY");
}

void loop() {
    const uint32_t now = millis();
#ifdef BW_SPECTRE
    while (Serial.available()) spectreInput(char(Serial.read()));
    spectrePoll(now);
#endif
    if (elapsed(now, lastHeartbeat, 1000)) {
        lastHeartbeat = now;
        Serial.printf("[CORE] uptime_ms=%lu free_heap=%u min_heap=%u\n",
                      static_cast<unsigned long>(now), ESP.getFreeHeap(),
                      ESP.getMinFreeHeap());
#ifdef BW_OLED
        if (displayReady) renderDisplay(now / 1000, ESP.getFreeHeap());
#endif
    }
    delay(1);
}
