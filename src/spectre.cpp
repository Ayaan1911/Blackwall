#include "spectre.h"
#ifdef BW_SPECTRE
#include "sentinel_channel.h"
#include <Arduino.h>
#include <WiFi.h>
#include <esp_wifi.h>
#include <ctype.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

namespace {
char command[96];
uint8_t commandLength = 0;
bool discardCommand = false;
char scopeSsid[33];
uint8_t scopeBssid[6];
uint8_t scopeChannel = 0;
uint8_t baselineChannel = 0;
bool scoped = false;
bool running = false;
bool scanning = false;
uint8_t windows = 0;
uint8_t observations = 0;
uint8_t errors = 0;
uint32_t coveredMs = 0;
uint32_t startedAt = 0;
uint32_t scanStartedAt = 0;
uint32_t nextAt = 0;

bool parseMac(const char *text, uint8_t *out) {
    for (int i = 0; i < 6; ++i) {
        const char high = text[i * 3], low = text[i * 3 + 1];
        if (!isxdigit(static_cast<unsigned char>(high)) ||
            !isxdigit(static_cast<unsigned char>(low))) return false;
        unsigned value = 0;
        if (sscanf(text + i * 3, "%2x", &value) != 1) return false;
        out[i] = uint8_t(value);
        if (i < 5 && text[i * 3 + 2] != ':') return false;
    }
    return true;
}

const char *authName(uint8_t mode) {
    switch (mode) {
        case WIFI_AUTH_OPEN: return "OPEN";
        case WIFI_AUTH_WEP: return "WEP";
        case WIFI_AUTH_WPA_PSK: return "WPA_PSK";
        case WIFI_AUTH_WPA2_PSK: return "WPA2_PSK";
        case WIFI_AUTH_WPA_WPA2_PSK: return "WPA_WPA2_PSK";
        case WIFI_AUTH_ENTERPRISE: return "ENTERPRISE";
        case WIFI_AUTH_WPA3_PSK: return "WPA3_PSK";
        case WIFI_AUTH_WPA2_WPA3_PSK: return "WPA2_WPA3_PSK";
        default: return "OTHER";
    }
}

void radioOff() {
    if (scanning) esp_wifi_scan_stop();
    WiFi.scanDelete();
    if (!WiFi.mode(WIFI_OFF)) ++errors;
    scanning = false;
    running = false;
}

void finish(const char *reason) {
    radioOff();
    const bool radioStopped = WiFi.getMode() == WIFI_OFF;
    if (!radioStopped) ++errors;
    Serial.printf("[SPECTRE] end=%s windows=%u/%u observations=%u errors=%u radio_off=%u elapsed_ms=%lu coverage_ms=%lu free_heap=%u min_heap=%u\n",
                  reason, windows, kSpectreWindows, observations, errors,
                  unsigned(radioStopped),
                  static_cast<unsigned long>(millis() - startedAt),
                  static_cast<unsigned long>(coveredMs),
                  ESP.getFreeHeap(), ESP.getMinFreeHeap());
}

void processCommand() {
    if (strcmp(command, "STOP") == 0) {
        if (running) finish("operator_stop");
        else Serial.println("[SPECTRE] idle");
        return;
    }
    if (strcmp(command, "START") == 0) {
        if (!scoped || running) { Serial.println("[SPECTRE] error=scope_required_or_busy"); return; }
        windows = observations = errors = 0;
        coveredMs = 0;
        startedAt = millis();
        nextAt = startedAt;
        running = true;
        Serial.printf("[SPECTRE] start channel=%u windows=%u dwell_ms=%lu period_ms=%lu radio=passive\n",
                      scopeChannel, kSpectreWindows, static_cast<unsigned long>(kSpectreDwellMs),
                      static_cast<unsigned long>(kSpectrePeriodMs));
        return;
    }
    if (strncmp(command, "BASELINE ", 9) == 0) {
        const char *value = command + 9;
        const size_t length = strlen(value);
        if (!scoped || running || length < 1 || length > 2 ||
            strspn(value, "0123456789") != length) {
            Serial.println("[SENTINEL] error=invalid_baseline_or_busy");
            return;
        }
        const unsigned channel = unsigned(atoi(value));
        if (channel < 1 || channel > 13) {
            Serial.println("[SENTINEL] error=invalid_baseline_channel");
            return;
        }
        baselineChannel = uint8_t(channel);
        Serial.printf("[SENTINEL] baseline_channel=%u volatile=1\n", baselineChannel);
        return;
    }
    if (strncmp(command, "SCOPE ", 6) != 0 || running) {
        Serial.println("[SPECTRE] error=command (SCOPE BSSID CHANNEL SSID, START, STOP)");
        return;
    }
    const char *mac = command + 6;
    const size_t remaining = strlen(mac);
    if (remaining < 21 || mac[17] != ' ' || !parseMac(mac, scopeBssid) ||
        (scopeBssid[0] & 1)) {
        scoped = false;
        Serial.println("[SPECTRE] error=invalid_scope");
        return;
    }
    const char *channelText = mac + 18;
    unsigned channel = 0;
    uint8_t digits = 0;
    while (digits < 2 && channelText[digits] >= '0' && channelText[digits] <= '9') {
        channel = channel * 10 + unsigned(channelText[digits] - '0');
        ++digits;
    }
    if (!digits || channelText[digits] != ' ' || channel < 1 || channel > 13) {
        scoped = false;
        Serial.println("[SPECTRE] error=invalid_channel");
        return;
    }
    const char *ssid = channelText + digits + 1;
    const size_t length = strlen(ssid);
    if (length < 1 || length > 32) {
        scoped = false;
        Serial.println("[SPECTRE] error=invalid_ssid_length");
        return;
    }
    memcpy(scopeSsid, ssid, length + 1);
    scopeChannel = uint8_t(channel);
    baselineChannel = 0;  // A new scope cannot inherit another target's baseline.
    scoped = true;
    Serial.printf("[SPECTRE] scope_set channel=%u ssid_len=%u; type START for one bounded session\n",
                  scopeChannel, unsigned(length));
}
}

void spectreSetup() {
    // Wi-Fi is off at boot. The first START alone initiates radio setup.
    Serial.println("[SPECTRE] idle radio=off; SCOPE BSSID CHANNEL SSID, then START");
}

void spectreInput(char input) {
    if (input == '\r') return;
    if (input == '\n') {
        command[commandLength] = '\0';
        if (!discardCommand && commandLength) processCommand();
        commandLength = 0;
        discardCommand = false;
        return;
    }
    if (discardCommand) return;
    if (commandLength + 1 >= sizeof(command) || (unsigned char)input < 32) {
        commandLength = 0;
        discardCommand = true;
        Serial.println("[SPECTRE] error=command_overflow_or_control");
        return;
    }
    command[commandLength++] = input;
}

void spectrePoll(uint32_t now) {
    if (!running) return;
    if (!scanning && int32_t(now - nextAt) >= 0) {
        if (windows >= kSpectreWindows) { finish("complete"); return; }
        WiFi.persistent(false);
        WiFi.setAutoReconnect(false);
        if (!WiFi.mode(WIFI_STA)) { ++errors; finish("radio_start_failed"); return; }
        const int16_t result = WiFi.scanNetworks(true, false, true, kSpectreDwellMs,
                                                 scopeChannel, nullptr, scopeBssid);
        if (result != WIFI_SCAN_RUNNING) { ++errors; finish("scan_start_failed"); return; }
        scanStartedAt = now;
        scanning = true;
        return;
    }
    if (!scanning) return;
    const int16_t found = WiFi.scanComplete();
    if (found == WIFI_SCAN_RUNNING && uint32_t(now - scanStartedAt) < kSpectreTimeoutMs) return;
    const uint32_t duration = now - scanStartedAt;
    ++windows;
    if (found < 0 || duration > kSpectreTimeoutMs) {
        ++errors;
        Serial.printf("[SPECTRE] window=%u error=scan_timeout_or_failure duration_ms=%lu\n",
                      windows, static_cast<unsigned long>(duration));
        esp_wifi_scan_stop();
    } else {
        // An upper-bound proxy for time tuned to the scoped channel, not RF airtime.
        const uint32_t coverage = duration < kSpectreDwellMs ? duration : kSpectreDwellMs;
        coveredMs += coverage;
        bool matched = false;
        // Results are bounded by the BSSID/channel filter; retain at most one per window.
        for (int16_t i = 0; i < found && i < 255; ++i) {
            String ssid;
            uint8_t auth = 0;
            int32_t rssi = 0, channel = 0;
            uint8_t *bssid = nullptr;
            if (!WiFi.getNetworkInfo(uint8_t(i), ssid, auth, rssi, bssid, channel)) continue;
            if (!bssid || memcmp(bssid, scopeBssid, 6) != 0 ||
                channel != scopeChannel || ssid != scopeSsid) continue;
            matched = true;
            ++observations;
            Serial.printf("[SPECTRE] window=%u ssid=%s bssid=%02X:%02X:%02X:%02X:%02X:%02X channel=%ld rssi=%ld auth=%s auth_code=%u observed_ms=%lu scan_ms=%lu coverage_ms=%lu free_heap=%u min_heap=%u\n",
                          windows, scopeSsid, bssid[0], bssid[1], bssid[2], bssid[3], bssid[4], bssid[5],
                          long(channel), long(rssi), authName(auth), auth,
                          static_cast<unsigned long>(now),
                          static_cast<unsigned long>(duration), static_cast<unsigned long>(coverage),
                          ESP.getFreeHeap(), ESP.getMinFreeHeap());
            if (baselineChannel) {
                const ChannelDecision decision = decideChannel(baselineChannel,
                                                                 uint8_t(channel),
                                                                 uint16_t(coverage), true);
                const char *verdict = decision == ChannelDecision::changed ? "channel_changed" :
                                      decision == ChannelDecision::unchanged ? "unchanged" :
                                      "insufficient_evidence";
                Serial.printf("[SENTINEL] verdict=%s baseline_channel=%u observed_channel=%ld coverage_ms=%lu observed_ms=%lu\n",
                              verdict, baselineChannel, long(channel),
                              static_cast<unsigned long>(coverage), static_cast<unsigned long>(now));
            }
            break;
        }
        if (!matched) Serial.printf("[SPECTRE] window=%u target=not_seen scan_ms=%lu coverage_ms=%lu\n",
                                    windows, static_cast<unsigned long>(duration),
                                    static_cast<unsigned long>(coverage));
    }
    WiFi.scanDelete();
    scanning = false;
    nextAt = scanStartedAt + kSpectrePeriodMs;
    if (windows >= kSpectreWindows) finish("complete");
}

void spectreSummary(char *out, size_t capacity) {
    snprintf(out, capacity, "SPECTRE %s\n%u/%u seen %u\nCov %lums\nErr %u Ch %u",
             running ? "RUN" : "IDLE", windows, kSpectreWindows, observations,
             static_cast<unsigned long>(coveredMs), errors, scopeChannel);
}
#endif
