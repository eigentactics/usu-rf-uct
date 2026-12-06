/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void hal_coex_set_wait_time(uint32_t first, uint32_t second);

void hal_set_extern_pti(uint32_t f1, uint32_t f2, uint32_t f0,
                        uint32_t f6, uint32_t f5, uint32_t f4)
{
    volatile uint32_t *const pti = (volatile uint32_t *)(uintptr_t)0x60035120u;
    uint32_t value;

    hal_coex_set_wait_time(2u, 2u);

    value = *pti;
    *pti = value & 0xffff0fffu;

    value = *pti;
    *pti = (value & 0xfffff0ffu) | ((f2 & 0x0fu) << 8);

    /* The low byte of shifted f1 can also set bits 8 through 11. */
    value = *pti;
    *pti = (value & 0xffffff0fu) | ((f1 & 0xffu) << 4);

    value = *pti;
    *pti = (value & 0xfffffff0u) | (f0 & 0x0fu);

    value = *pti;
    *pti = (value & 0xf0ffffffu) | ((f6 & 0x0fu) << 24);

    value = *pti;
    *pti = (value & 0xff0fffffu) | ((f5 & 0x0fu) << 20);

    value = *pti;
    *pti = (value & 0xfff0ffffu) | ((f4 & 0x0fu) << 16);
}
