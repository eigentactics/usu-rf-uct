/*
 * Reconstructed EFR32xG21 RAIL RAC receive state classification.
 * SPDX-FileCopyrightText: Silicon Laboratories Inc.
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Zlib
 */
#include <stdint.h>

#define REG32(address) (*(volatile uint32_t *)(uintptr_t)(address))

uint32_t sli_rail_18d623885a7822cbda696ea8d328c784(void)
{
    uint32_t state;
    do {
        state = (REG32(0xb802000c) >> 24) & 15u;
        if (state != 11) {
            return (state == 9 || state == 12) ? 2 : 0;
        }
    } while (REG32(0xb8020070) & 0x10000u);
    return 0;
}
