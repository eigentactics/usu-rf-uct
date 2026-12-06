/*
 * Reconstructed EFR32xG21 RAIL radio timer exponent selection.
 * SPDX-FileCopyrightText: Silicon Laboratories Inc.
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Zlib
 */
#include <stdint.h>

uint32_t sli_rail_cce7d85484c61679fa453be43f3b41ca(uint64_t clocks)
{
    uint64_t maximum = 2000000;
    for (uint32_t exponent = 1; exponent <= 15; ++exponent) {
        if (clocks <= maximum) {
            return exponent;
        }
        maximum <<= 1;
    }
    return UINT8_MAX;
}
