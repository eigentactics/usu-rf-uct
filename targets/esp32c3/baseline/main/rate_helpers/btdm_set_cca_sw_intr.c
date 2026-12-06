/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

uint32_t btdm_set_cca_sw_intr(uint32_t enable)
{
    volatile uint32_t *const reg =
        (volatile uint32_t *)(uintptr_t)0x6003100Cu;
    const uint32_t mask = 0x00080000u;
    uint32_t value = *reg;

    if (enable != 0u)
        value |= mask;
    else
        value &= ~mask;

    *reg = value;
    return enable;
}
