#include "sentinel_session.h"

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
static_assert(!sameBssid(kFirstBssid, kChangedBssid), "changed BSSID is a new identity");
static_assert(decideSession(kAbsent, true, sameBssid(kFirstBssid, kChangedBssid)) ==
                  SentinelReason::not_applicable,
              "a different BSSID cannot recover or miss the old baseline");
static_assert(decideSession(kAbsent, false, true) == SentinelReason::not_applicable,
              "unconfigured baseline cannot produce an event");
static_assert(kSentinelEventCapacity * sizeof(SentinelEventV1) <= 256,
              "event storage must remain bounded to 256 bytes");
