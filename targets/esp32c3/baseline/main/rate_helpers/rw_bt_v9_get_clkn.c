/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

uint32_t rw_bt_v9_get_clkn(void)
{
    volatile uint32_t *const clkn =
        (volatile uint32_t *)(uintptr_t)UINT32_C(0x6003101c);

    *clkn = *clkn | UINT32_C(0x80000000);

    while ((*clkn & UINT32_C(0x80000000)) != 0) {
    }

    return *clkn & UINT32_C(0x0fffffff);
}
