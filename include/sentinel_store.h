#pragma once
#include "sentinel_session.h"
#include <stddef.h>
#include <string.h>

// One fixed NVS blob. All bytes are zero-initialized before encoding so the
// checksum is deterministic, including structure padding.
constexpr uint32_t kStoreMagic = 0x42575331; // BWS1
constexpr uint16_t kStoreVersion = 1;
struct StoredEventV1 {
    SentinelBaselineV1 baseline;
    uint8_t windows, adequateWindows, observations, errors, completed;
    uint16_t coverageMs;
    uint32_t sessionStartedMs, eventUptimeMs;
    uint8_t scopedChannel, reason;
};
struct StoredStateV1 {
    uint32_t magic;
    uint16_t version, bytes;
    SentinelBaselineV1 baseline;
    StoredEventV1 events[kSentinelEventCapacity];
    uint8_t next, count;
    uint32_t crc;
};
static_assert(sizeof(StoredStateV1) <= 512, "NVS state must stay bounded");

enum class StoreValidation : uint8_t { ok, corrupt, unsupported_version };
inline uint32_t storeCrc(const StoredStateV1 &state) {
    const uint8_t *p = reinterpret_cast<const uint8_t *>(&state);
    uint32_t crc = 0xFFFFFFFF;
    for (size_t i = 0; i < offsetof(StoredStateV1, crc); ++i) {
        crc ^= p[i];
        for (uint8_t bit = 0; bit < 8; ++bit)
            crc = (crc >> 1) ^ ((crc & 1) ? 0xEDB88320UL : 0);
    }
    return ~crc;
}
inline bool validBaseline(const SentinelBaselineV1 &b, bool allowEmpty) {
    if (allowEmpty && b.version == 0) {
        for (size_t i = 0; i < sizeof(b); ++i)
            if (reinterpret_cast<const uint8_t *>(&b)[i]) return false;
        return true;
    }
    if (b.version != kSentinelBaselineVersion || b.channel < 1 || b.channel > 13 ||
        (b.bssid[0] & 1)) return false;
    size_t n = 0;
    while (n < sizeof(b.ssid) && b.ssid[n]) ++n;
    return n > 0 && n < sizeof(b.ssid);
}
inline StoreValidation validateStore(const StoredStateV1 &s) {
    if (s.magic != kStoreMagic) return StoreValidation::corrupt;
    if (s.version != kStoreVersion) return StoreValidation::unsupported_version;
    if (s.bytes != sizeof(s) || s.crc != storeCrc(s) ||
        s.next >= kSentinelEventCapacity || s.count > kSentinelEventCapacity ||
        !validBaseline(s.baseline, true) || (s.count && !s.baseline.version))
        return StoreValidation::corrupt;
    for (uint8_t i = 0; i < s.count; ++i) {
        const uint8_t slot = (s.next + kSentinelEventCapacity - s.count + i) % kSentinelEventCapacity;
        const StoredEventV1 &e = s.events[slot];
        if (!validBaseline(e.baseline, false) || e.baseline.version != s.baseline.version ||
            strcmp(e.baseline.ssid, s.baseline.ssid) ||
            !sameBssid(e.baseline.bssid, s.baseline.bssid) ||
            e.scopedChannel < 1 || e.scopedChannel > 13 ||
            e.windows > kSpectreWindows || e.adequateWindows > e.windows ||
            e.observations > e.windows || e.completed > 1 ||
            e.reason < uint8_t(SentinelReason::known_ap_seen) ||
            e.reason > uint8_t(SentinelReason::session_incomplete)) return StoreValidation::corrupt;
    }
    return StoreValidation::ok;
}
inline void encodeStore(StoredStateV1 &s, const SentinelBaselineV1 &baseline,
                        const SentinelEventV1 *events, uint8_t next, uint8_t count) {
    memset(&s, 0, sizeof(s));
    s.magic = kStoreMagic; s.version = kStoreVersion; s.bytes = sizeof(s);
    s.baseline = baseline; s.next = next; s.count = count;
    for (uint8_t i = 0; i < kSentinelEventCapacity; ++i) {
        const SentinelEventV1 &src = events[i];
        StoredEventV1 &dst = s.events[i];
        dst.baseline = src.baseline;
        dst.windows = src.observation.windows;
        dst.adequateWindows = src.observation.adequateWindows;
        dst.observations = src.observation.observations;
        dst.errors = src.observation.errors;
        dst.completed = src.observation.completed ? 1 : 0;
        dst.coverageMs = src.observation.coverageMs;
        dst.sessionStartedMs = src.sessionStartedMs;
        dst.eventUptimeMs = src.eventUptimeMs;
        dst.scopedChannel = src.scopedChannel;
        dst.reason = uint8_t(src.reason);
    }
    s.crc = storeCrc(s);
}
inline void decodeStore(const StoredStateV1 &s, SentinelBaselineV1 &baseline,
                        SentinelEventV1 *events, uint8_t &next, uint8_t &count) {
    baseline = s.baseline; next = s.next; count = s.count;
    for (uint8_t i = 0; i < kSentinelEventCapacity; ++i) {
        const StoredEventV1 &src = s.events[i];
        SentinelEventV1 &dst = events[i];
        memset(&dst, 0, sizeof(dst));
        dst.baseline = src.baseline;
        dst.observation = {src.windows, src.adequateWindows, src.observations,
                           src.errors, src.coverageMs, src.completed != 0};
        dst.sessionStartedMs = src.sessionStartedMs;
        dst.eventUptimeMs = src.eventUptimeMs;
        dst.scopedChannel = src.scopedChannel;
        dst.reason = SentinelReason(src.reason);
    }
}
