/*
 * Reconstructed EFR32xG21 RAIL state-conditional sequencer field update.
 * SPDX-FileCopyrightText: Silicon Laboratories Inc.
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Zlib
 */
#include <stdint.h>

#define REG32(address) (*(volatile uint32_t *)(uintptr_t)(address))

void sli_rail_98702195dd5df205b66d73f7f1b701b5(uint32_t state, uint32_t value)
{
    if (((REG32(0xb802000c) >> 24) & 15u) == state) {
        REG32(0xb0001f3c) = (REG32(0xb0001f3c) & ~0xf0u) | (value << 4);
    }
}
