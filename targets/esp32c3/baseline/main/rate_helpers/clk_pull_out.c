/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint32_t ets_delay_us(uint32_t);
extern int phy_printf(const char *, ...);

uint32_t clk_pull_out(uint32_t value)
{
    volatile uint32_t *const pin_ctrl = (volatile uint32_t *)(uintptr_t)0x60009000u;

    ets_delay_us(5000u);

    uint32_t old = *pin_ctrl;
    *pin_ctrl = (old & ~0xFu) | (value & 0xFu);

    uint32_t readback = *pin_ctrl;
    phy_printf("check PIN CTRL = 0x%x\n", (unsigned int)readback);

    return ets_delay_us(5000u);
}
