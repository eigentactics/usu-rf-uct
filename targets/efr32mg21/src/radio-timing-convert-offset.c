/*
 * Reconstructed EFR32xG21 RAIL scaled timing offset.
 * SPDX-FileCopyrightText: Silicon Laboratories Inc.
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Zlib
 */
#include <stdint.h>

extern volatile uint32_t sli_rail_9c2a5a1193e307c22559a2580488663c;

uint32_t sli_rail_06b1ea13261364007801a74aa7e1e357(int32_t offset)
{
    int64_t product = (int64_t)offset * sli_rail_9c2a5a1193e307c22559a2580488663c;
    uint32_t scaled = (uint32_t)((uint64_t)(product + (1 << 24)) >> 25) - 128;
    return (int32_t)scaled < 0 ? 0 : scaled;
}
