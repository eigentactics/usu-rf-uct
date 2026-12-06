/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void interrupt_set_wrapper(uint32_t, uint32_t, uint32_t, uint32_t);
extern void bt_pll_track_debug(void *);
extern void interrupt_handler_set_wrapper(uint32_t, void (*)(void *), void *);
extern uint32_t interrupt_on_wrapper(uint32_t);

uint32_t bt_pll_track_start(void)
{
    volatile uint32_t *const pll_reg =
        (volatile uint32_t *)(uintptr_t)0x60011084u;

    *pll_reg |= 0x00020800u;
    interrupt_set_wrapper(0u, 5u, 4u, 1u);
    interrupt_handler_set_wrapper(4u, bt_pll_track_debug, (void *)0);
    return interrupt_on_wrapper(4u);
}
