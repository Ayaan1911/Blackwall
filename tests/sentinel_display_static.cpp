#include "sentinel_display.h"

constexpr bool sameText(const char *a, const char *b) {
    return *a == *b && (*a == '\0' || sameText(a + 1, b + 1));
}
constexpr size_t textLength(const char *s) {
    return *s ? 1 + textLength(s + 1) : 0;
}

constexpr SentinelDisplayState noBaseline = {
    false, false, false, SentinelReason::not_applicable, AlertDecision::operational,
    0, 0, 0, 0, 0, 0
};
constexpr SentinelDisplayState restoredHistory = {
    true, false, false, SentinelReason::not_applicable, AlertDecision::operational,
    3, 0, 0, 0, 0, 0
};
constexpr SentinelDisplayState seen = {
    true, false, true, SentinelReason::known_ap_seen, AlertDecision::evidence,
    4, 3, 2, 0, 6, 360
};
constexpr SentinelDisplayState missed = {
    true, false, true, SentinelReason::known_ap_not_seen, AlertDecision::raised,
    4, 3, 0, 0, 6, 360
};
constexpr SentinelDisplayState suppressed = {
    true, false, true, SentinelReason::known_ap_not_seen, AlertDecision::suppressed,
    4, 3, 0, 0, 6, 360
};
constexpr SentinelDisplayState failed = {
    true, false, true, SentinelReason::scan_failed, AlertDecision::raised,
    2, 2, 0, 1, 6, 120
};
constexpr SentinelDisplayState poor = {
    true, false, true, SentinelReason::coverage_insufficient, AlertDecision::raised,
    2, 3, 0, 0, 6, 200
};
constexpr SentinelDisplayState stopped = {
    true, false, true, SentinelReason::session_incomplete, AlertDecision::operational,
    3, 1, 0, 0, 6, 120
};

static_assert(sameText(sentinelDisplayResult(noBaseline), "No baseline"), "no baseline");
static_assert(sameText(sentinelDisplayResult(restoredHistory), "History only"),
              "restored history is not a new result");
static_assert(sameText(sentinelDisplayResult(seen), "Scoped AP seen"), "presence evidence");
static_assert(sameText(sentinelDisplayResult(missed), "ALERT scoped not seen"),
              "adequate sampled absence applies to exact scope");
static_assert(sameText(sentinelDisplayResult(suppressed), "SUPPR scoped not seen"),
              "suppression is visible and is not a new event");
static_assert(suppressed.eventCount == missed.eventCount, "suppression retains ring count");
static_assert(sameText(sentinelDisplayResult(failed), "ALERT scan failed"), "scan error");
static_assert(sameText(sentinelDisplayResult(poor), "ALERT poor coverage"), "coverage");
static_assert(sameText(sentinelDisplayResult(stopped), "Operator STOP"), "operator stop");
static_assert(textLength(sentinelDisplayResult(suppressed)) < kSentinelDisplayLineBytes,
              "longest status fits 128-pixel row");
static_assert(sentinelCoverageOverLimit(UINT32_MAX) &&
              !sentinelCoverageOverLimit(9999), "large coverage uses bounded label");
static_assert(sizeof("Cov >9999ms Err 255") <= kSentinelDisplayLineBytes,
              "largest coverage/error row fits");
static_assert(sizeof("IDLE 255/3 seen 255") <= kSentinelDisplayLineBytes,
              "largest scan count row fits");
static_assert(sizeof("Events 255/4 Ch 255") <= kSentinelDisplayLineBytes,
              "largest event/channel row fits");
