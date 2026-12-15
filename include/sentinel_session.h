#pragma once
#include <stdint.h>
#include "spectre.h"

constexpr uint8_t kSentinelBaselineVersion = 1;
constexpr uint8_t kSentinelEventCapacity = 4;
constexpr uint16_t kSentinelMinCoveragePerWindowMs = 100;

enum class SentinelReason : uint8_t {
    not_applicable,
    known_ap_seen,
    known_ap_not_seen,
    scan_failed,
    coverage_insufficient,
    session_incomplete,
};

struct SentinelBaselineV1 {
    uint8_t version;  // zero means no configured baseline
    uint8_t channel;
    uint8_t bssid[6];
    char ssid[33];
};

struct SentinelSessionSummary {
    uint8_t windows;
    uint8_t adequateWindows;
    uint8_t observations;
    uint8_t errors;
    uint16_t coverageMs;
    bool completed;
};

struct SentinelEventV1 {
    SentinelBaselineV1 baseline;
    SentinelSessionSummary observation;
    uint32_t sessionStartedMs;
    uint32_t eventUptimeMs;
    uint8_t scopedChannel;
    SentinelReason reason;
};

constexpr bool sameBssid(const uint8_t *left, const uint8_t *right,
                         uint8_t index = 0) {
    return index == 6 || (left[index] == right[index] &&
                          sameBssid(left, right, uint8_t(index + 1)));
}

// A miss is meaningful only after all scheduled windows completed without a
// scan error and each had at least the documented coverage proxy threshold.
constexpr SentinelReason decideSession(const SentinelSessionSummary &sample,
                                       bool baselineConfigured,
                                       bool sameIdentity) {
    return !baselineConfigured || !sameIdentity ? SentinelReason::not_applicable
         : sample.errors ? SentinelReason::scan_failed
         : !sample.completed || sample.windows != kSpectreWindows
             ? SentinelReason::session_incomplete
         : sample.adequateWindows != kSpectreWindows ||
           sample.coverageMs < kSpectreWindows * kSentinelMinCoveragePerWindowMs
             ? SentinelReason::coverage_insufficient
         : sample.observations ? SentinelReason::known_ap_seen
         : SentinelReason::known_ap_not_seen;
}

constexpr SentinelReason decideSessionEnd(const SentinelSessionSummary &sample,
                                          bool baselineConfigured, bool sameIdentity,
                                          bool operatorStopped) {
    return !baselineConfigured || !sameIdentity ? SentinelReason::not_applicable
         : operatorStopped ? SentinelReason::session_incomplete
         : decideSession(sample, baselineConfigured, sameIdentity);
}
