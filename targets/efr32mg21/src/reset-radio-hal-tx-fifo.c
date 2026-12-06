/*
 * Reconstructed EFR32xG21 RAIL radio HAL TX FIFO reset.
 * SPDX-FileCopyrightText: Silicon Laboratories Inc.
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Zlib
 */
#include <stdint.h>

#define REG32(address) (*(volatile uint32_t *)(uintptr_t)(address))

void sli_rail_cd2294a9b77625e0ea5276bdf2a90514(void)
{
    const uint32_t status = REG32(0x540040ecu);
    REG32(0x540060ecu) = 4;
    REG32(0x540060e0u) = 4;
    REG32(0x54004030u) = 1;
    REG32(0x5400602cu) = 0x2000;
    if (status & 4u) {
        REG32(0x540060e0u) = 4;
        REG32(0x540050ecu) = 4;
    }
}
