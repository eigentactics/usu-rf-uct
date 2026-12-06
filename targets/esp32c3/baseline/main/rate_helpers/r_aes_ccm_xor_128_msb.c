/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

uint32_t r_aes_ccm_xor_128_msb(uint32_t dst, uint32_t lhs,
                               uint32_t rhs, uint32_t count)
{
    const int32_t limit = (int32_t)count;
    int32_t i = 0;

    while (i < limit) {
        uint8_t right = *(const volatile uint8_t *)
            (uintptr_t)(rhs + (uint32_t)(15 - i));
        uint8_t left = *(const volatile uint8_t *)
            (uintptr_t)(lhs + (uint32_t)i);

        *(volatile uint8_t *)(uintptr_t)(dst + (uint32_t)i) =
            (uint8_t)(right ^ left);
        i = (i == 127) ? -128 : i + 1;
    }

    return dst;
}
