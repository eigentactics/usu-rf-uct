/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

uint32_t rw_le_cs_set_txpwr(uint32_t txpwr)
{
    volatile uint32_t *const reg = (volatile uint32_t *)(uintptr_t)0x3ffb0210u;
    const uint32_t old_value = *reg;
    const uint32_t new_value = (old_value & 0xff00ffffu)
                             | ((txpwr & 0xffu) << 16);
    *reg = new_value;
    return new_value;
}
