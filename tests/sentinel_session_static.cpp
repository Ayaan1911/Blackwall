#include "sentinel_session.h"
#include "sentinel_policy.h"

// Synthetic AP identities and sessions. No phone or router identifier appears here.
constexpr uint8_t kFirstBssid[6] = {0x02, 0x10, 0x20, 0x30, 0x40, 0x50};
constexpr uint8_t kChangedBssid[6] = {0x02, 0x10, 0x20, 0x30, 0x40, 0x51};
constexpr SentinelSessionSummary kPresent = {3, 3, 2, 0, 360, true};
constexpr SentinelSessionSummary kAbsent = {3, 3, 0, 0, 360, true};
constexpr SentinelSessionSummary kScanError = {3, 2, 0, 1, 240, true};
constexpr SentinelSessionSummary kPoorCoverage = {3, 2, 0, 0, 320, true};
constexpr SentinelSessionSummary kStopped = {1, 1, 0, 0, 120, false};

static_assert(decideSession(kPresent, true, true) == SentinelReason::known_ap_seen,
              "a seen known AP is not an absence event");
static_assert(decideSession(kAbsent, true, true) == SentinelReason::known_ap_not_seen,
              "three adequate misses support a bounded not-seen event");
static_assert(decideSession(kScanError, true, true) == SentinelReason::scan_failed,
              "a scan error must not be called absence");
static_assert(decideSession(kPoorCoverage, true, true) == SentinelReason::coverage_insufficient,
              "poor per-window coverage must not be called absence");
static_assert(decideSession(kStopped, true, true) == SentinelReason::session_incomplete,
              "operator STOP must not be called absence");
constexpr SentinelSessionSummary kStoppedWithError = {1, 0, 0, 1, 0, false};
static_assert(decideSessionEnd(kStoppedWithError, true, true, true) ==
                  SentinelReason::session_incomplete,
              "explicit STOP stays operational even when radio shutdown reports an error");
static_assert(decideSessionEnd(kStoppedWithError, true, true, false) ==
                  SentinelReason::scan_failed,
              "failed scan startup stays a scan-health condition");
static_assert(!sameBssid(kFirstBssid, kChangedBssid), "changed BSSID is a new identity");
static_assert(decideSession(kAbsent, true, sameBssid(kFirstBssid, kChangedBssid)) ==
                  SentinelReason::not_applicable,
              "a different BSSID cannot recover or miss the old baseline");
static_assert(decideSession(kAbsent, false, true) == SentinelReason::not_applicable,
              "unconfigured baseline cannot produce an event");
static_assert(kSentinelEventCapacity * sizeof(SentinelEventV1) <= 256,
              "event storage must remain bounded to 256 bytes");

// Synthetic alert policy checks; no real AP identity or capture is used.
static_assert(decideAlert(SentinelReason::known_ap_seen, false,
                          SentinelReason::not_applicable, 0, 100) == AlertDecision::evidence,
              "normal presence is evidence, never an alert");
static_assert(decideAlert(SentinelReason::known_ap_not_seen, false,
                          SentinelReason::not_applicable, 0, 100) == AlertDecision::raised,
              "first adequate absence raises an alert");
static_assert(decideAlert(SentinelReason::known_ap_not_seen, true,
                          SentinelReason::known_ap_not_seen, 100, 100 + 299999) ==
                  AlertDecision::suppressed, "equivalent alert inside cooldown is suppressed");
static_assert(!retainEvent(AlertDecision::suppressed) &&
              retainEvent(AlertDecision::evidence) && retainEvent(AlertDecision::raised),
              "only repeated alerts are omitted from the four-event history");
static_assert(decideAlert(SentinelReason::known_ap_not_seen, true,
                          SentinelReason::known_ap_not_seen, 100, 100 + 300000) ==
                  AlertDecision::raised, "equivalent alert at cooldown boundary is retained");
static_assert(decideAlert(SentinelReason::scan_failed, true,
                          SentinelReason::known_ap_not_seen, 100, 200) == AlertDecision::raised,
              "a changed alert reason must not be suppressed");
static_assert(decideAlert(SentinelReason::coverage_insufficient, true,
                          SentinelReason::scan_failed, 100, 200) == AlertDecision::raised,
              "poor coverage and scan failure remain distinct");
static_assert(decideAlert(SentinelReason::session_incomplete, true,
                          SentinelReason::known_ap_not_seen, 100, 200) == AlertDecision::operational,
              "operator STOP is not an absence or health alert");
static_assert(decideAlert(SentinelReason::known_ap_not_seen, false,
                          SentinelReason::known_ap_not_seen, 100, 200) == AlertDecision::raised,
              "reboot resets cooldown instead of comparing old uptime");
static_assert(decideAlert(SentinelReason::known_ap_not_seen, true,
                          SentinelReason::known_ap_not_seen, 0xFFFFFF00ULL,
                          extendUptime(0xFFFFFF00ULL, 0xFFFFFF00UL, 0x00000020UL)) ==
                  AlertDecision::suppressed, "cooldown survives millis wrap");
static_assert(decideAlert(SentinelReason::known_ap_not_seen, true,
                          SentinelReason::known_ap_not_seen, 0xFFFF0000ULL,
                          extendUptime(0xFFFF0000ULL, 0xFFFF0000UL, 0x00040000UL)) ==
                  AlertDecision::raised, "elapsed cooldown survives millis wrap");
