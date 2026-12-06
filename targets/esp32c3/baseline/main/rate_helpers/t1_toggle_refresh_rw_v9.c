/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void rw_le_v9_error_print(void);
extern uint32_t rw_le_v9_evt_refresh(uint32_t address, uint32_t enable);

uint32_t t1_toggle_refresh_rw_v9(void)
{
    volatile uint32_t *const reg0 =
        (volatile uint32_t *)(uintptr_t)0x60020000u;
    volatile uint32_t *const reg7c =
        (volatile uint32_t *)(uintptr_t)0x6002007cu;

    *reg0 |= 0x400u;
    *reg7c |= 1u;

    rw_le_v9_error_print();
    const uint32_t result = rw_le_v9_evt_refresh(0x3fcd0100u, 1u);

    *reg0 |= 0x400u;
    return result;
}
