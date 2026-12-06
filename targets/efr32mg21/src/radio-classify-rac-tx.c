/*
 * Reconstructed EFR32xG21 RAIL RAC transmit state classification.
 * SPDX-FileCopyrightText: Silicon Laboratories Inc.
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Zlib
 */
#include <stdint.h>

#define REG32(address) (*(volatile uint32_t *)(uintptr_t)(address))

uint32_t sli_rail_4bcf13a8aca9daa76feae0225ecd6008(void)
{
    uint32_t state;
    do {
        state = (REG32(0xb802000c) >> 24) & 15u;
        if (state != 7) {
            return (state == 3 || state == 5 || state == 6) ? 2 : 0;
        }
    } while (REG32(0xb8020130));
    return 0;
}
