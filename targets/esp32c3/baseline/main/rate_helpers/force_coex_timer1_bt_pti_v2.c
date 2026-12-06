/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

void force_coex_timer1_bt_pti_v2(uint32_t pti, uint32_t unused)
{
    volatile uint32_t *const reg =
        (volatile uint32_t *)(uintptr_t)0x600350b0u;
    uint32_t value = *reg;

    (void)unused;
    *reg = (value & 0xf0ffffffu) | ((pti << 24) & 0x0f000000u);
}
