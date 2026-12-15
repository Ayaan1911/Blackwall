#pragma once
#include <stdint.h>

// First SENTINEL rule. The caller must establish that an observation belongs
// to the configured AP; this rule never infers absence from a missed scan.
enum class ChannelDecision : uint8_t {
    insufficient_evidence,
    unchanged,
    changed,
};

constexpr ChannelDecision decideChannel(uint8_t baselineChannel,
                                         uint8_t observedChannel,
                                         uint16_t coverageMs,
                                         bool exactTarget) {
    return !exactTarget || coverageMs == 0 ||
                   baselineChannel < 1 || baselineChannel > 13 ||
                   observedChannel < 1 || observedChannel > 13
               ? ChannelDecision::insufficient_evidence
               : baselineChannel == observedChannel
                   ? ChannelDecision::unchanged
                   : ChannelDecision::changed;
}
