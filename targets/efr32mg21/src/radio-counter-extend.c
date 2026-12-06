/*
 * Reconstructed EFR32xG21 RAIL extension of a captured radio counter.
 * SPDX-FileCopyrightText: Silicon Laboratories Inc.
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Zlib
 */
#include <stdint.h>

extern uint64_t sli_rail_c51be8ee5a1368e218ec48a993030c0a(void);

uint64_t sli_rail_d719a3d2ca6e46eb867c00e49830ab76(uint32_t low, uint32_t past)
{
    uint64_t current = sli_rail_c51be8ee5a1368e218ec48a993030c0a();
    uint32_t high = current >> 32;
    if (past) {
        high -= low > (uint32_t)current;
    } else {
        high += low < (uint32_t)current;
    }
    return (uint64_t)(high & 3u) << 32 | low;
}
