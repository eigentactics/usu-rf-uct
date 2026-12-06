/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

uint32_t rw_bt_v9_set_currentrxdescptr(uint32_t value)
{
    volatile uint32_t *const reg = (volatile uint32_t *)(uintptr_t)0x6003142cu;
    const uint32_t previous = *reg;
    const uint32_t descriptor = value & 0x7fffu;

    *reg = (previous & 0xffff8000u) | descriptor;
    return descriptor;
}
