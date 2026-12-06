/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

/* The original returns the value left in RV32 register a0 by this call. */
extern uint32_t ets_delay_us(uint32_t);

uint32_t set_chan_freq_sub(uint32_t freq)
{
    volatile uint32_t *const freq_reg =
        (volatile uint32_t *)(uintptr_t)0x6000e150u;
    volatile uint32_t *const ctrl_reg =
        (volatile uint32_t *)(uintptr_t)0x6000e0c4u;
    volatile uint32_t *const status_reg =
        (volatile uint32_t *)(uintptr_t)0x6000e168u;

    uint32_t value = *freq_reg;
    *freq_reg = (value & 0xf00fffffu) | (freq << 20);

    value = *ctrl_reg;
    *ctrl_reg = (value & 0xffffff00u) | ((freq << 1) & 0xffu);

    while ((*status_reg & 0x80000000u) != 0u) {
    }

    value = *ctrl_reg;
    *ctrl_reg = value | 0x100u;
    value = *ctrl_reg;
    *ctrl_reg = value & 0xfffffeffu;

    uint32_t result = ets_delay_us(1u);

    while ((*status_reg & 0x80000000u) != 0u) {
    }

    return result;
}
