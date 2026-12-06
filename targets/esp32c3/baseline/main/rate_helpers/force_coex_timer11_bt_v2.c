/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

void force_coex_timer11_bt_v2(uint32_t unused)
{
    (void)unused;

    volatile uint32_t *reg = (volatile uint32_t *)(uintptr_t)0x60035100u;
    uint32_t value = *reg;
    *reg = value | 0xd0000000u;
}
