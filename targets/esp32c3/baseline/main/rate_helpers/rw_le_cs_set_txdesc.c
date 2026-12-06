/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

uint32_t rw_le_cs_set_txdesc(uint32_t desc, uint32_t value)
{
    volatile uint32_t *word =
        (volatile uint32_t *)(uintptr_t)(desc + UINT32_C(20));
    uint32_t old = *word;

    *word = (old & UINT32_C(0x8000ffff)) |
            ((value & UINT32_C(0x7fff)) << 16);
    return desc;
}
