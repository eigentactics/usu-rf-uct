/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

uint32_t rw_ble_write_buf(uint32_t dst, uint32_t src, uint32_t count)
{
    const uint32_t end = count << 2;

    for (uint32_t offset = 0; offset != end; offset += 4u) {
        uint32_t word = *(const volatile uint32_t *)(uintptr_t)(src + offset);
        *(volatile uint32_t *)(uintptr_t)(dst + offset) = word;
    }

    return dst;
}
