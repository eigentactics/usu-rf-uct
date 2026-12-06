/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

uint32_t rw_le_v9_set_etptr(uint32_t value)
{
    volatile uint32_t *const reg = (volatile uint32_t *)(uintptr_t)0x60031024u;
    const uint32_t old = *reg;
    const uint32_t shifted = value << 16;

    *reg = (old & UINT32_C(0xffff)) | shifted;
    return shifted;
}
