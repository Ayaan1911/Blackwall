#pragma once
#include <stdio.h>
#include <stdint.h>
#include "sentinel_policy.h"

// SSD1306 text size 1 fits 21 characters on the provisional 128-pixel display.
constexpr size_t kSentinelDisplayLineBytes = 22;
struct SentinelDisplayState {
    bool baseline;
    bool running;
    bool hasResult;
    SentinelReason reason;
    AlertDecision decision;
    uint8_t eventCount;
    uint8_t windows;
    uint8_t seen;
    uint8_t errors;
    uint8_t channel;
    uint32_t coverageMs;
};

constexpr const char *sentinelDisplayResult(const SentinelDisplayState &s) {
    return !s.baseline ? "No baseline"
         : !s.hasResult ? (s.running ? "Sampling scoped AP" :
                           s.eventCount ? "History only" : "No result")
         : s.reason == SentinelReason::known_ap_seen ? "Scoped AP seen"
         : s.reason == SentinelReason::known_ap_not_seen ?
             (s.decision == AlertDecision::suppressed ? "SUPPR scoped not seen" :
                                                        "ALERT scoped not seen")
         : s.reason == SentinelReason::scan_failed ?
             (s.decision == AlertDecision::suppressed ? "SUPPR scan failed" :
                                                        "ALERT scan failed")
         : s.reason == SentinelReason::coverage_insufficient ?
             (s.decision == AlertDecision::suppressed ? "SUPPR poor coverage" :
                                                        "ALERT poor coverage")
         : s.reason == SentinelReason::session_incomplete ? "Operator STOP"
         : "No result";
}

constexpr bool sentinelCoverageOverLimit(uint32_t value) { return value > 9999; }

inline void formatSentinelDisplay(const SentinelDisplayState &s,
                                  char (&lines)[4][kSentinelDisplayLineBytes]) {
    snprintf(lines[0], sizeof(lines[0]), "%s %u/3 seen %u",
             s.running ? "RUN" : "IDLE", s.windows, s.seen);
    snprintf(lines[1], sizeof(lines[1]), "%s", sentinelDisplayResult(s));
    if (s.channel)
        snprintf(lines[2], sizeof(lines[2]), "Events %u/4 Ch %u", s.eventCount, s.channel);
    else
        snprintf(lines[2], sizeof(lines[2]), "Events %u/4 Ch --", s.eventCount);
    if (!sentinelCoverageOverLimit(s.coverageMs))
        snprintf(lines[3], sizeof(lines[3]), "Cov %lums Err %u",
                 static_cast<unsigned long>(s.coverageMs), s.errors);
    else
        snprintf(lines[3], sizeof(lines[3]), "Cov >9999ms Err %u", s.errors);
}
