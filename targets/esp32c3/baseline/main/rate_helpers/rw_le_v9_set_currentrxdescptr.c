/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

uint32_t rw_le_v9_set_currentrxdescptr(uint32_t ptr)
{
    volatile uint32_t *const reg = (volatile uint32_t *)(uintptr_t)0x60031024u;
    uint32_t old = *reg;
    uint32_t masked = ptr & 0x00007fffu;

    *reg = (old & 0xffff8000u) | masked;
    return masked;
}
