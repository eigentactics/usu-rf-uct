/*
 * Reconstructed EFR32xG21 RAIL protocol timer compare enable.
 * SPDX-FileCopyrightText: Silicon Laboratories Inc.
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Zlib
 */
#include <stdint.h>

uint32_t sli_rail_bda0c15173302986042c4866e7e8cb7e(uint32_t channel)
{
    uintptr_t address = UINT32_C(0xb801c000) + (channel + 16u) * 16u;
    return *(const volatile uint32_t *)address & 1u;
}
