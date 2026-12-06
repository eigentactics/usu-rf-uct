/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void ets_delay_us(uint32_t);

int hal_mac_deinit(void)
{
    volatile uint32_t *const reg = (volatile uint32_t *)(uintptr_t)0x60033ca0u;

    *reg |= 0x00ff1000u;
    ets_delay_us(20u);

    while ((*reg & 0x00006000u) != 0u) {
    }

    ets_delay_us(5u);
    return 0;
}
