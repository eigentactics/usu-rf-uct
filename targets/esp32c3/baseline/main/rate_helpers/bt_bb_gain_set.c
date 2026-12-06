/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void bt_agc_gain_max(uint32_t gain);

#define MMIO32(addr) (*(volatile uint32_t *)(uintptr_t)(addr))

void bt_bb_gain_set(void)
{
    MMIO32(0x6001c094u) |= 1u;
    MMIO32(0x60011854u) |= 1u;
    MMIO32(0x6001104cu) |= 4u;
    MMIO32(0x60011854u) =
        (MMIO32(0x60011854u) & 0xfffffe03u) | 0xf0u;
    MMIO32(0x60011854u) |= 1u;

    const uint32_t gain_first = MMIO32(0x6001c0a4u);
    const uint32_t gain_second = MMIO32(0x6001c0a4u);
    bt_agc_gain_max((gain_first >> 15) & 0x7fu);

    MMIO32(0x60011850u) =
        (MMIO32(0x60011850u) & 0xf01fffffu) |
        (((gain_second >> 22) & 0x7fu) << 21);
    MMIO32(0x60011848u) =
        (MMIO32(0x60011848u) & 0xff00ffffu) | 0x00500000u;
    MMIO32(0x6001184cu) |= 0x04000000u;
    MMIO32(0x6001184cu) =
        (MMIO32(0x6001184cu) & 0xfff80000u) | 0x2710u;
}

#undef MMIO32
