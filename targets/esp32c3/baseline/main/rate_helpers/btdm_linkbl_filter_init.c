/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

uint32_t btdm_linkbl_filter_init(uint32_t mode)
{
    volatile uint32_t *const reg =
        (volatile uint32_t *)(uintptr_t)UINT32_C(0x60031304);
    uint32_t value = *reg & UINT32_C(0x0000ffff);

    if (mode != 0)
        value |= UINT32_C(0xffff0000);

    *reg = value;
    return mode;
}
