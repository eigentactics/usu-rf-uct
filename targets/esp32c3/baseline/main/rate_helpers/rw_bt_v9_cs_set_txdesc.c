/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

uint32_t rw_bt_v9_cs_set_txdesc(uint32_t address, uint32_t value)
{
    volatile uint32_t *const word =
        (volatile uint32_t *)(uintptr_t)(address + UINT32_C(24));
    const uint32_t old = *word;

    *word = (old & UINT32_C(0x8000FFFF)) |
            ((value << 16) & UINT32_C(0x7FFF0000));

    return address;
}
