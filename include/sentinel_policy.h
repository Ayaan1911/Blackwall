#pragma once
#include "sentinel_session.h"

// Extend the continuously polled 32-bit millis clock so a cooldown also works
// across wrap. A reboot starts a new epoch; this clock is never persisted.
constexpr uint32_t kSentinelAlertCooldownMs = 300000;
constexpr uint64_t extendUptime(uint64_t elapsed, uint32_t previous,
                                uint32_t current) {
    return elapsed + uint32_t(current - previous);
}

enum class AlertDecision : uint8_t { evidence, operational, raised, suppressed };
constexpr bool retainEvent(AlertDecision decision) {
    return decision != AlertDecision::suppressed;
}

constexpr bool isAlertReason(SentinelReason reason) {
    return reason == SentinelReason::known_ap_not_seen ||
           reason == SentinelReason::scan_failed ||
           reason == SentinelReason::coverage_insufficient;
}

constexpr AlertDecision decideAlert(SentinelReason reason, bool armed,
                                    SentinelReason previous, uint64_t previousMs,
                                    uint64_t nowMs) {
    return reason == SentinelReason::known_ap_seen ? AlertDecision::evidence
         : !isAlertReason(reason) ? AlertDecision::operational
         : armed && reason == previous && nowMs >= previousMs &&
           nowMs - previousMs < kSentinelAlertCooldownMs
             ? AlertDecision::suppressed : AlertDecision::raised;
}
