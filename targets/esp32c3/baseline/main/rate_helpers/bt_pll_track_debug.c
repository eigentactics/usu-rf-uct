/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint32_t bt_track_pll_cap(void);

uint32_t bt_pll_track_debug(void)
{
    volatile uint32_t *const reg =
        (volatile uint32_t *)(uintptr_t)0x60011090u;

    *reg = *reg | UINT32_C(0x00020800);
    return bt_track_pll_cap();
}
