/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

uint32_t rw_le_v9_set_rawstp_et(uint32_t address, uint32_t value)
{
    volatile uint32_t *const words = (volatile uint32_t *)(uintptr_t)address;

    uint32_t low = words[0];
    words[0] = (low & UINT32_C(0x0000ffff)) | (value << 16);

    uint32_t high = words[1];
    words[1] = (high & UINT32_C(0xfffff000)) |
               ((value >> 16) & UINT32_C(0x00000fff));

    return address;
}
