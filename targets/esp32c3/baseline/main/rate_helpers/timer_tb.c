/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void t0_start_toggle(void);
extern int phy_printf(const char *, ...);

uint32_t timer_tb(void)
{
    volatile uint32_t *const config = (volatile uint32_t *)(uintptr_t)0x6001f000u;
    volatile uint32_t *const status = (volatile uint32_t *)(uintptr_t)0x6001f074u;
    volatile uint32_t *const clear = (volatile uint32_t *)(uintptr_t)0x6001f07cu;

    t0_start_toggle();

    while ((*status & 1u) == 0u) {
    }

    *clear |= 1u;
    *config &= 0x7fffffffu;

    while ((*status & 1u) != 0u) {
    }

    return (uint32_t)phy_printf("timer done!\n");
}
