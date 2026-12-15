#include "sentinel_channel.h"

// Synthetic authorized observations; compile-time assertions exercise the
// decision rule without invoking a radio or embedding any real AP identifier.
static_assert(decideChannel(2, 2, 120, true) == ChannelDecision::unchanged,
              "matching target on baseline channel must stay quiet");
static_assert(decideChannel(2, 10, 120, true) == ChannelDecision::changed,
              "matching target on a different channel must be reported");
static_assert(decideChannel(2, 10, 120, false) == ChannelDecision::insufficient_evidence,
              "another AP cannot change this baseline");
static_assert(decideChannel(2, 10, 0, true) == ChannelDecision::insufficient_evidence,
              "zero-coverage input cannot support a decision");
static_assert(decideChannel(0, 10, 120, true) == ChannelDecision::insufficient_evidence,
              "unconfigured baseline cannot support a decision");
static_assert(decideChannel(2, 14, 120, true) == ChannelDecision::insufficient_evidence,
              "invalid observed channel cannot support a decision");
