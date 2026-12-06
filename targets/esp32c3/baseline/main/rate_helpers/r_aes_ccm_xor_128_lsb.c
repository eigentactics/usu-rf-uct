/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

uint32_t r_aes_ccm_xor_128_lsb(uint32_t dst, uint32_t lhs,
                              uint32_t rhs, uint32_t count,
                              uint32_t offset)
{
    const uint32_t start = (uint8_t)(15u - offset);
    const int32_t limit = (int32_t)count;

    for (int32_t i = 0; i < limit; i = (i == 127) ? -128 : i + 1) {
        const uint32_t index = start - (uint32_t)i;
        const uint8_t left =
            *(const volatile uint8_t *)(uintptr_t)(lhs + index);
        const uint8_t right =
            *(const volatile uint8_t *)(uintptr_t)(rhs + (uint32_t)i);

        *(volatile uint8_t *)(uintptr_t)(dst + index) = (uint8_t)(left ^ right);
    }

    return dst;
}
