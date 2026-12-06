/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

void force_coex_timer0_wifi_v2(uint32_t arg)
{
    (void)arg;

    volatile uint32_t *const reg =
        (volatile uint32_t *)(uintptr_t)0x600350a8u;
    uint32_t value = *reg;
    *reg = value | 0x90000000u;
}
