/*
 * Reconstructed EFR32xG21 RAIL RTCC counter clock rate.
 * SPDX-FileCopyrightText: Silicon Laboratories Inc.
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Zlib
 */
#include <stdint.h>

#define REG32(address) (*(volatile uint32_t *)(uintptr_t)(address))

extern uint32_t CMU_ClockFreqGet(uint32_t clock);

uint32_t sli_rail_71aca977b0b0dada253660a43297fafa(void)
{
    uint32_t rate = CMU_ClockFreqGet(28);
    if (REG32(0x58000008) & 8) {
        return rate;
    }
    return rate / (1u << ((REG32(0x58000008) >> 4) & 15u));
}
