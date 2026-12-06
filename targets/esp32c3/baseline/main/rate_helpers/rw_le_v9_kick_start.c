/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

uint32_t rw_le_v9_kick_start(uint32_t value)
{
    volatile uint32_t *const reg =
        (volatile uint32_t *)(uintptr_t)UINT32_C(0x60031100);

    value &= UINT32_C(0x0000000f);

    uint32_t current = *reg;
    *reg = (current & UINT32_C(0xfffffff0)) | value;

    current = *reg;
    *reg = current | UINT32_C(0x80000000);

    return value;
}
