#include "spectre.h"
#ifdef BW_SPECTRE
#include "sentinel_channel.h"
#include "sentinel_session.h"
#include "sentinel_policy.h"
#include "sentinel_display.h"
#include "sentinel_store.h"
#include <Arduino.h>
#include <Preferences.h>
#include <nvs.h>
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
SentinelBaselineV1 baseline = {};
SentinelEventV1 eventRing[kSentinelEventCapacity] = {};
uint8_t eventNext = 0;
uint8_t eventCount = 0;
bool alertArmed = false;
SentinelReason lastAlertReason = SentinelReason::not_applicable;
uint64_t lastAlertAtMs = 0;
uint32_t suppressedCount = 0;
uint32_t lastSuppressedUptimeMs = 0;
bool hasDisplayResult = false;
SentinelReason displayReason = SentinelReason::not_applicable;
AlertDecision displayDecision = AlertDecision::operational;
bool clockReady = false;
uint32_t lastClockRawMs = 0;
uint64_t extendedClockMs = 0;
bool storeBlocked = false;
bool storeDirty = false;
uint32_t storeDueAt = 0;
bool scoped = false;
bool running = false;
bool scanning = false;
uint8_t windows = 0;
uint8_t observations = 0;
uint8_t errors = 0;
uint8_t adequateWindows = 0;
uint32_t coveredMs = 0;
uint32_t startedAt = 0;
uint32_t scanStartedAt = 0;
uint32_t nextAt = 0;

uint64_t updateClock(uint32_t rawMs) {
    if (!clockReady) {
        clockReady = true;
        lastClockRawMs = rawMs;
        extendedClockMs = rawMs;
    } else {
        extendedClockMs = extendUptime(extendedClockMs, lastClockRawMs, rawMs);
        lastClockRawMs = rawMs;
    }
    return extendedClockMs;
}

bool matchesBaseline(const SentinelBaselineV1 &b, const char *ssid, const uint8_t *mac) {
    return b.version == kSentinelBaselineVersion &&
           strcmp(b.ssid, ssid) == 0 && sameBssid(b.bssid, mac);
}

void queueStore() {
    storeDirty = true;
    storeDueAt = millis() + 750;
}

void saveStore() {
    if (!storeDirty || storeBlocked || running) return;
    StoredStateV1 state;
    encodeStore(state, baseline, eventRing, eventNext, eventCount);
    Preferences prefs;
    const bool opened = prefs.begin("bw-sentinel", false);
    const bool saved = opened && prefs.putBytes("state", &state, sizeof(state)) == sizeof(state);
    if (opened) prefs.end();
    if (saved) storeDirty = false;
    Serial.printf("[SENTINEL] persistence_save=%s events=%u\n", saved ? "ok" : "failed", eventCount);
    if (!saved) storeBlocked = true;
}

void restoreStore() {
    nvs_handle_t handle;
    esp_err_t status = nvs_open("bw-sentinel", NVS_READONLY, &handle);
    if (status == ESP_ERR_NVS_NOT_FOUND) {
        Serial.println("[SENTINEL] persistence_restore=absent");
        return;
    }
    if (status != ESP_OK) {
        Serial.println("[SENTINEL] persistence_restore=error_open");
        storeBlocked = true;
        return;
    }
    size_t bytes = 0;
    status = nvs_get_blob(handle, "state", nullptr, &bytes);
    if (status == ESP_ERR_NVS_NOT_FOUND) {
        nvs_close(handle);
        Serial.println("[SENTINEL] persistence_restore=absent");
        return;
    }
    if (status != ESP_OK) {
        nvs_close(handle);
        storeBlocked = true;
        Serial.println("[SENTINEL] persistence_restore=error_read");
        return;
    }
    if (bytes != sizeof(StoredStateV1)) {
        nvs_close(handle);
        storeBlocked = true;
        Serial.println("[SENTINEL] persistence_restore=unsupported_size");
        return;
    }
    StoredStateV1 state = {};
    status = nvs_get_blob(handle, "state", &state, &bytes);
    nvs_close(handle);
    if (status != ESP_OK || bytes != sizeof(state)) {
        storeBlocked = true;
        Serial.println("[SENTINEL] persistence_restore=error_read");
        return;
    }
    const StoreValidation result = validateStore(state);
    if (result != StoreValidation::ok) {
        storeBlocked = true;
        Serial.printf("[SENTINEL] persistence_restore=%s\n",
                      result == StoreValidation::unsupported_version ? "unsupported_version" : "corrupt");
        return;
    }
    decodeStore(state, baseline, eventRing, eventNext, eventCount);
    Serial.printf("[SENTINEL] persistence_restore=ok baseline=%u events=%u\n",
                  baseline.version != 0, eventCount);
}

bool clearStore() {
    Preferences prefs;
    if (!prefs.begin("bw-sentinel", false)) return false;
    const bool cleared = !prefs.isKey("state") || prefs.remove("state");
    prefs.end();
    if (!cleared) return false;
    memset(&baseline, 0, sizeof(baseline));
    memset(eventRing, 0, sizeof(eventRing));
    eventNext = eventCount = 0;
    scopeChannel = 0;
    scoped = false;
    storeBlocked = storeDirty = false;
    alertArmed = false;
    lastAlertReason = SentinelReason::not_applicable;
    lastAlertAtMs = 0;
    suppressedCount = lastSuppressedUptimeMs = 0;
    hasDisplayResult = false;
    displayReason = SentinelReason::not_applicable;
    displayDecision = AlertDecision::operational;
    return true;
}

bool storeSelfTest() {
    SentinelBaselineV1 b = {};
    b.version = kSentinelBaselineVersion; b.channel = 6;
    b.bssid[0] = 2; b.bssid[5] = 1;
    memcpy(b.ssid, "synthetic-ap", 13);
    SentinelEventV1 ring[kSentinelEventCapacity] = {};
    uint8_t next = 0, count = 0;
    for (uint32_t n = 1; n <= 5; ++n) {
        ring[next].baseline = b;
        ring[next].observation = {3, 3, 1, 0, 360, true};
        ring[next].sessionStartedMs = n * 1000;
        ring[next].eventUptimeMs = n * 1000 + 400;
        ring[next].scopedChannel = 6;
        ring[next].reason = SentinelReason::known_ap_seen;
        next = uint8_t((next + 1) % kSentinelEventCapacity);
        if (count < kSentinelEventCapacity) ++count;
    }
    StoredStateV1 record;
    encodeStore(record, b, ring, next, count);
    if (validateStore(record) != StoreValidation::ok) return false;
    SentinelBaselineV1 restored = {};
    SentinelEventV1 restoredRing[kSentinelEventCapacity] = {};
    uint8_t restoredNext = 0, restoredCount = 0;
    decodeStore(record, restored, restoredRing, restoredNext, restoredCount);
    if (restoredCount != 4 || restoredNext != 1 ||
        strcmp(restored.ssid, b.ssid) || !sameBssid(restored.bssid, b.bssid)) return false;
    for (uint8_t i = 0; i < 4; ++i)
        if (restoredRing[(restoredNext + i) % 4].sessionStartedMs != uint32_t(i + 2) * 1000)
            return false;
    uint8_t otherMac[6] = {2, 0, 0, 0, 0, 2};
    if (!matchesBaseline(b, b.ssid, b.bssid) ||
        matchesBaseline(b, b.ssid, otherMac) ||
        matchesBaseline(b, "other-ap", b.bssid)) return false;
    record.events[0].coverageMs ^= 1;
    if (validateStore(record) != StoreValidation::corrupt) return false;
    record.events[0].coverageMs ^= 1;
    record.version = 2;
    if (validateStore(record) != StoreValidation::unsupported_version) return false;
    return true;
}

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

const char *reasonName(SentinelReason reason) {
    switch (reason) {
        case SentinelReason::known_ap_seen: return "known_ap_seen";
        case SentinelReason::known_ap_not_seen: return "known_ap_not_seen";
        case SentinelReason::scan_failed: return "scan_failed";
        case SentinelReason::coverage_insufficient: return "coverage_insufficient";
        case SentinelReason::session_incomplete: return "session_incomplete";
        default: return "not_applicable";
    }
}

void printEvent(const SentinelEventV1 &event) {
    const uint8_t *mac = event.baseline.bssid;
    const SentinelSessionSummary &sample = event.observation;
    Serial.printf("[SENTINEL] event reason=%s baseline_version=%u baseline_ssid=%s baseline_bssid=%02X:%02X:%02X:%02X:%02X:%02X baseline_channel=%u scan_channel=%u windows=%u/%u adequate_windows=%u seen=%u scan_errors=%u coverage_ms=%u session_started_ms=%lu event_uptime_ms=%lu\n",
                  reasonName(event.reason), event.baseline.version, event.baseline.ssid,
                  mac[0], mac[1], mac[2], mac[3], mac[4], mac[5],
                  event.baseline.channel, event.scopedChannel,
                  sample.windows, kSpectreWindows, sample.adequateWindows,
                  sample.observations, sample.errors, sample.coverageMs,
                  static_cast<unsigned long>(event.sessionStartedMs),
                  static_cast<unsigned long>(event.eventUptimeMs));
}

void recordSession(const char *endReason) {
    const bool sameIdentity = matchesBaseline(baseline, scopeSsid, scopeBssid);
    const SentinelSessionSummary sample = {
        windows, adequateWindows, observations, errors, uint16_t(coveredMs),
        strcmp(endReason, "complete") == 0
    };
    const SentinelReason reason = decideSessionEnd(sample, baseline.version != 0,
                                                   sameIdentity,
                                                   strcmp(endReason, "operator_stop") == 0);
    if (reason == SentinelReason::not_applicable) return;
    const uint32_t rawNow = millis();
    const uint64_t now = updateClock(rawNow);
    const AlertDecision decision = decideAlert(reason, alertArmed,
                                                lastAlertReason, lastAlertAtMs, now);
    hasDisplayResult = true;
    displayReason = reason;
    displayDecision = decision;
    if (!retainEvent(decision)) {
        if (suppressedCount != UINT32_MAX) ++suppressedCount;
        lastSuppressedUptimeMs = rawNow;
        Serial.printf("[SENTINEL] alert=suppressed reason=%s age_ms=%llu cooldown_ms=%lu suppressed=%lu windows=%u adequate_windows=%u scan_errors=%u coverage_ms=%u\n",
                      reasonName(reason), static_cast<unsigned long long>(now - lastAlertAtMs),
                      static_cast<unsigned long>(kSentinelAlertCooldownMs),
                      static_cast<unsigned long>(suppressedCount), sample.windows,
                      sample.adequateWindows, sample.errors, sample.coverageMs);
        return;
    }
    if (decision == AlertDecision::raised) {
        Serial.printf("[SENTINEL] alert=raised reason=%s cooldown_ms=%lu prior_suppressed=%lu\n",
                      reasonName(reason), static_cast<unsigned long>(kSentinelAlertCooldownMs),
                      static_cast<unsigned long>(suppressedCount));
        alertArmed = true;
        lastAlertReason = reason;
        lastAlertAtMs = now;
        suppressedCount = 0;
    } else if (decision == AlertDecision::evidence) {
        Serial.println("[SENTINEL] alert=none reason=known_ap_seen evidence=1");
        alertArmed = false;  // A seen AP ends the previous alert condition.
    } else {
        Serial.printf("[SENTINEL] alert=none reason=%s operational=1\n", reasonName(reason));
    }
    SentinelEventV1 &event = eventRing[eventNext];
    event.baseline = baseline;
    event.observation = sample;
    event.sessionStartedMs = startedAt;
    event.eventUptimeMs = rawNow;
    event.scopedChannel = scopeChannel;
    event.reason = reason;
    eventNext = uint8_t((eventNext + 1) % kSentinelEventCapacity);
    if (eventCount < kSentinelEventCapacity) ++eventCount;
    printEvent(event);
    queueStore();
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
    recordSession(reason);
}

void processCommand() {
    if (strcmp(command, "PERSIST TEST") == 0) {
        Serial.printf("[SENTINEL] persistence_selftest=%s\n", storeSelfTest() ? "pass" : "fail");
        return;
    }
    if (strcmp(command, "CLEAR STORED") == 0) {
        if (running) { Serial.println("[SENTINEL] error=busy"); return; }
        Serial.printf("[SENTINEL] persistence_clear=%s\n", clearStore() ? "ok" : "failed");
        return;
    }
    if (strcmp(command, "STOP") == 0) {
        if (running) finish("operator_stop");
        else Serial.println("[SPECTRE] idle");
        return;
    }
    if (strcmp(command, "EVENTS") == 0) {
        if (running) { Serial.println("[SENTINEL] error=busy"); return; }
        Serial.printf("[SENTINEL] stored_events=%u/%u\n", eventCount,
                      kSentinelEventCapacity);
        const uint8_t first = uint8_t((eventNext + kSentinelEventCapacity - eventCount) %
                                      kSentinelEventCapacity);
        for (uint8_t i = 0; i < eventCount; ++i)
            printEvent(eventRing[(first + i) % kSentinelEventCapacity]);
        Serial.printf("[SENTINEL] cooldown_armed=%u reason=%s suppressed=%lu last_suppressed_uptime_ms=%lu cooldown_ms=%lu epoch=boot\n",
                      unsigned(alertArmed), reasonName(lastAlertReason),
                      static_cast<unsigned long>(suppressedCount),
                      static_cast<unsigned long>(lastSuppressedUptimeMs),
                      static_cast<unsigned long>(kSentinelAlertCooldownMs));
        return;
    }
    if (strcmp(command, "START") == 0) {
        if (!scoped || running) { Serial.println("[SPECTRE] error=scope_required_or_busy"); return; }
        windows = observations = errors = 0;
        adequateWindows = 0;
        coveredMs = 0;
        hasDisplayResult = false;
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
        if (storeBlocked) { Serial.println("[SENTINEL] error=storage_blocked_clear_required"); return; }
        if (baseline.version != 0) { Serial.println("[SENTINEL] error=baseline_exists_clear_required"); return; }
        baseline.version = kSentinelBaselineVersion;
        baseline.channel = uint8_t(channel);
        memcpy(baseline.bssid, scopeBssid, sizeof(baseline.bssid));
        memcpy(baseline.ssid, scopeSsid, sizeof(baseline.ssid));
        memset(eventRing, 0, sizeof(eventRing));
        eventNext = eventCount = 0;
        queueStore();
        Serial.printf("[SENTINEL] baseline_set version=%u channel=%u persistence=pending event_capacity=%u\n",
                      baseline.version, baseline.channel, kSentinelEventCapacity);
        return;
    }
    if (strncmp(command, "SCOPE ", 6) != 0 || running) {
        Serial.println("[SPECTRE] error=command (SCOPE BSSID CHANNEL SSID, START, STOP)");
        return;
    }
    const char *mac = command + 6;
    const size_t remaining = strlen(mac);
    uint8_t candidateBssid[6] = {};
    if (remaining < 21 || mac[17] != ' ' || !parseMac(mac, candidateBssid) ||
        (candidateBssid[0] & 1)) {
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
        Serial.println("[SPECTRE] error=invalid_channel");
        return;
    }
    const char *ssid = channelText + digits + 1;
    const size_t length = strlen(ssid);
    if (length < 1 || length > 32) {
        Serial.println("[SPECTRE] error=invalid_ssid_length");
        return;
    }
    if (baseline.version != 0 && !matchesBaseline(baseline, ssid, candidateBssid)) {
        Serial.println("[SENTINEL] error=baseline_identity_locked_clear_required");
        return;
    }
    memcpy(scopeBssid, candidateBssid, sizeof(scopeBssid));
    memset(scopeSsid, 0, sizeof(scopeSsid));
    memcpy(scopeSsid, ssid, length + 1);
    scopeChannel = uint8_t(channel);
    scoped = true;
    Serial.printf("[SPECTRE] scope_set channel=%u ssid_len=%u; type START for one bounded session\n",
                  scopeChannel, unsigned(length));
}
}

void spectreSetup() {
    // Wi-Fi is off at boot. The first START alone initiates radio setup.
    restoreStore();
    updateClock(millis());
    Serial.println("[SENTINEL] alert_cooldown=reset reason=boot; restored_events_are_history");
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
    // The argument was sampled before serial commands were processed; refresh
    // here so STOP cannot move the extended clock backwards.
    updateClock(millis());
    if (!running) {
        if (storeDirty && !storeBlocked && int32_t(now - storeDueAt) >= 0) saveStore();
        return;
    }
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
        if (coverage >= kSentinelMinCoveragePerWindowMs) ++adequateWindows;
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
            if (baseline.version == kSentinelBaselineVersion) {
                const ChannelDecision decision = decideChannel(baseline.channel,
                                                                 uint8_t(channel),
                                                                 uint16_t(coverage), true);
                const char *verdict = decision == ChannelDecision::changed ? "channel_changed" :
                                      decision == ChannelDecision::unchanged ? "unchanged" :
                                      "insufficient_evidence";
                Serial.printf("[SENTINEL] verdict=%s baseline_channel=%u observed_channel=%ld coverage_ms=%lu observed_ms=%lu\n",
                              verdict, baseline.channel, long(channel),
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

void spectreDisplayLines(char (&lines)[4][22]) {
    const SentinelDisplayState state = {
        baseline.version != 0, running, hasDisplayResult, displayReason,
        displayDecision, eventCount, windows, observations, errors,
        scopeChannel, coveredMs
    };
    formatSentinelDisplay(state, lines);
}
#endif
