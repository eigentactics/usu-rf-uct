/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void bt_track_pll_cap(void);

uint32_t ble_pll_track_refesh(void)
{
    volatile uint32_t *const status = (volatile uint32_t *)(uintptr_t)0x60011088u;
    volatile uint32_t *const control = (volatile uint32_t *)(uintptr_t)0x60011090u;
    int refresh = 0;

    if ((*status & 0x00008000u) != 0u) {
        *control = *control | 0x00008000u;
        refresh = 1;
    }

    if ((*status & 0x00010000u) != 0u) {
        *control = *control | 0x00010000u;
        refresh = 1;
    }

    if (refresh)
        bt_track_pll_cap();

    return 0u;
}
