/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint8_t fcc_mode_sel;
extern int phy_printf(const char *, ...);

uint32_t tx_contin_en(uint32_t mode)
{
    volatile uint32_t *const reg =
        (volatile uint32_t *)(uintptr_t)0x600310d0u;

    fcc_mode_sel = (uint8_t)mode;

    uint32_t value = *reg & 0xfff87fffu;
    if (mode == 1u) {
        *reg = value | 0x00008000u;
        return (uint32_t)phy_printf(" Tx continuous test!\n");
    }

    *reg = value;
    return (uint32_t)phy_printf(" Tx packet test!\n");
}
