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

    hal_coex_set_wait_time(2u, 2u);

    *pti = *pti & 0xffff0fffu;
    *pti = (*pti & 0xfffff0ffu) | ((f2 & 0xfu) << 8);
    *pti = (*pti & 0xffffff0fu) | ((f1 & 0xfu) << 4);
    *pti = (*pti & 0xfffffff0u) | (f0 & 0xfu);
    *pti = (*pti & 0xf0ffffffu) | ((f6 & 0xfu) << 24);
    *pti = (*pti & 0xff0fffffu) | ((f5 & 0xfu) << 20);
    *pti = (*pti & 0xfff0ffffu) | ((f4 & 0xfu) << 16);
}
