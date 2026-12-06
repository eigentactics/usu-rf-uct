/*
 * Reconstructed EFR32xG21 RAIL startup timing preparation.
 * SPDX-FileCopyrightText: Silicon Laboratories Inc.
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Zlib
 */
#include <stdint.h>

#define REG32(address) (*(volatile uint32_t *)(uintptr_t)(address))

extern void sli_rail_f39a1761ed365f497139ce798b981b67(const void *profile);
extern uint32_t sli_rail_06b1ea13261364007801a74aa7e1e357(int32_t offset);
extern volatile uint32_t sli_rail_f9bca167b18e7011edfdb6d3ce9531c6[4];

uint32_t sli_rail_43ae21a22b6204273e89e527a423910e(uint32_t delay)
{
    uint32_t offset = 60000;
    if (delay) {
        sli_rail_f39a1761ed365f497139ce798b981b67((const void *)(uintptr_t)REG32(0xb0001ffc));
        const uint32_t extra = sli_rail_f9bca167b18e7011edfdb6d3ce9531c6[3];
        const uint32_t base = sli_rail_f9bca167b18e7011edfdb6d3ce9531c6[2];
        offset = delay * 1000 - 3500 + extra - base;
    }
    return sli_rail_06b1ea13261364007801a74aa7e1e357((int32_t)offset);
}
