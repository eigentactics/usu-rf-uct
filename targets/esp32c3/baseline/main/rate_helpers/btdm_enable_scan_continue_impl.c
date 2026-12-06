/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

uint32_t btdm_enable_scan_continue_impl(uint32_t enable)
{
    volatile uint32_t *const reg =
        (volatile uint32_t *)(uintptr_t)UINT32_C(0x60031048);
    uint32_t value = *reg;

    if (enable != 0)
        value |= UINT32_C(8);
    else
        value &= ~UINT32_C(8);

    *reg = value;
    return enable;
}
