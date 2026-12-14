#pragma once
#include <stdint.h>

constexpr bool elapsed(uint32_t now, uint32_t previous, uint32_t interval) {
    return uint32_t(now - previous) >= interval;
}

static_assert(!elapsed(999, 0, 1000), "Do not run early");
static_assert(elapsed(1000, 0, 1000), "Run at deadline");
static_assert(!elapsed(0x10, 0xfffffff0, 33), "Rollover must not run early");
static_assert(elapsed(0x10, 0xfffffff0, 32), "Rollover must reach deadline");
