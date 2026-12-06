/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

uint32_t r_lld_cca_force_tx(uint32_t enable)
{
    volatile uint32_t *const reg = (volatile uint32_t *)(uintptr_t)0x60011004u;
    uint32_t value = *reg;

    if (enable != 0u)
        value = (value & ~0x400u) | 0x802u;
    else
        value &= ~0xC02u;

    *reg = value;
    return enable;
}
