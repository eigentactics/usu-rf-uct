/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

/* The original returns the value left in a0 by its last delay call. */
extern uint32_t ets_delay_us(uint32_t);

uint32_t bt_rx_force(uint32_t enable)
{
    volatile uint32_t *const control =
        (volatile uint32_t *)(uintptr_t)0x6001c080u;
    volatile uint32_t *const rx =
        (volatile uint32_t *)(uintptr_t)0x60006110u;

    uint32_t value = *control;
    *control = enable ? (value | 0xc0u) : (value & ~0xc0u);
    (void)ets_delay_us(10u);

    value = *rx;
    *rx = (value & ~0x300u) | 0x200u;
    uint32_t result = ets_delay_us(1u);

    value = *rx;
    *rx = value | 0x300u;

    if (enable == 0u) {
        result = ets_delay_us(1u);
        value = *rx;
        *rx = value & ~0x300u;
    }

    return result;
}
