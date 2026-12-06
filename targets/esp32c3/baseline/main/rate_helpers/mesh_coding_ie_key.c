/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

uint32_t mesh_coding_ie_key(uint32_t key_addr, uint32_t ie_addr)
{
    if (key_addr == 0 || ie_addr == 0)
        return 258;

    for (uint32_t i = 0; i < 6; ++i) {
        volatile uint8_t *dst =
            (volatile uint8_t *)(uintptr_t)(ie_addr + 26u + i);
        const volatile uint8_t *src =
            (const volatile uint8_t *)(uintptr_t)(key_addr + i);
        uint8_t value = *dst;
        uint8_t key = *src;
        *dst = (uint8_t)(value ^ key);
    }

    return 0;
}
