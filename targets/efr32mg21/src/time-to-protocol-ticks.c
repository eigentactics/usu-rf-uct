/*
 * Reconstructed EFR32xG21 RAIL fixed-point conversion to protocol ticks.
 * SPDX-FileCopyrightText: Silicon Laboratories Inc.
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Zlib
 */
#include <stdint.h>

extern const volatile uint32_t sli_rail_cd01ef0a536530215319ced12540ac0b;
extern const volatile uint32_t sli_rail_28b654493fd84ce3d4a1eafa51d2de06;
#define TIMER_LIMIT (*(const volatile uint32_t *)UINT32_C(0xb801c038))

uint64_t sli_rail_91df45e96a2874f76867d6f26ae534a0(uint32_t time)
{
    uint32_t low = time & UINT32_C(0x3fffffff);
    uint32_t epoch = time >> 30;
    uint64_t fraction = (uint64_t)sli_rail_cd01ef0a536530215319ced12540ac0b * low;
    uint32_t ticks = (uint32_t)((fraction + UINT32_C(0x80000000)) >> 32);
    ticks += sli_rail_28b654493fd84ce3d4a1eafa51d2de06 * low;
    uint32_t limit = TIMER_LIMIT;
    if (ticks > limit) {
        ticks -= limit + 1u;
        epoch = (epoch + 1u) & 3u;
    }
    return (uint64_t)epoch << 32 | ticks;
}
