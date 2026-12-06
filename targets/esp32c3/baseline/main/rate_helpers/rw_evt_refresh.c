/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint32_t evt_refresh_ind;
extern void rw_le_rx_status_print(uint32_t addr);
extern uint32_t rw_le_rxundone(uint32_t addr);

static inline volatile uint32_t *word_at(uint32_t addr)
{
    return (volatile uint32_t *)(uintptr_t)addr;
}

uint32_t rw_evt_refresh(uint32_t arg)
{
    if ((*word_at(0x60031214u) & 8u) == 0u)
        return arg;

    *word_at(0x60031218u) |= 8u;

    for (uint32_t addr = 0x3ffb0000u; addr < 0x3ffb0040u; addr += 4u)
        *word_at(addr) &= ~UINT32_C(0x30);

    if (arg != 0u) {
        *word_at(0x3ffb02a0u) &= ~UINT32_C(0x8000);
        *word_at(0x3ffb02b0u) &= ~UINT32_C(0x8000);

        rw_le_rx_status_print(0x3ffb02c0u);
        rw_le_rx_status_print(0x3ffb02d0u);
        (void)rw_le_rxundone(0x3ffb02c0u);
        arg = rw_le_rxundone(0x3ffb02d0u);
    }

    *(volatile uint32_t *)&evt_refresh_ind = 1u;
    return arg;
}
