/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

uint32_t rw_bt_v9_set_rxundone(uint32_t arg)
{
    volatile uint32_t *reg = (volatile uint32_t *)(uintptr_t)arg;
    const uint32_t mask = UINT32_C(0x00008000);

    if ((*reg & mask) != 0) {
        uint32_t value = *reg;
        *reg = value & ~mask;
    }

    return arg;
}
