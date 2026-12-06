/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

uint32_t rw_le_v9_set_status_et(uint32_t address, uint32_t status)
{
    volatile uint32_t *word = (volatile uint32_t *)(uintptr_t)address;
    uint32_t previous = *word;
    *word = (previous & ~UINT32_C(0x38)) |
            ((status << 3) & UINT32_C(0x38));
    return address;
}
