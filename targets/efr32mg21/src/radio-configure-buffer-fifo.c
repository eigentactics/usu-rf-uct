/*
 * Reconstructed EFR32xG21 RAIL RF packet buffer FIFO setup.
 * SPDX-FileCopyrightText: Silicon Laboratories Inc.
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Zlib
 */
#include <stdint.h>

#define REG32(address) (*(volatile uint32_t *)(uintptr_t)(address))

void sli_rail_32732aa1d78833fa65026efd536f2c3e(const uint32_t *configuration)
{
    REG32(0xb8006048) = 0xf0;
    REG32(0xb8005048) = 0xa0;
    uint32_t offset = configuration[18];
    REG32(0x540040c0) = 1;
    REG32(0x54004098) = 0xfc;
    REG32(0x5400409c) = offset;
    REG32(0x540040bc) = 0x2000;
}
