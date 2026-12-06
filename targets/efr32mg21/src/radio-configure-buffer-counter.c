/*
 * Reconstructed EFR32xG21 RAIL buffer controller counter configuration.
 * SPDX-FileCopyrightText: Silicon Laboratories Inc.
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Zlib
 */
#include <stdint.h>

#define REG32(address) (*(volatile uint32_t *)(uintptr_t)(address))

void sli_rail_cdbd2ef4368f95ff8e91482f629bd134(uint32_t limit, uint32_t initial)
{
    REG32(0x54004060) = 1;
    REG32(0x54004038) = initial;
    REG32(0x5400403c) = limit;
    REG32(0x5400405c) = 4095;
}
