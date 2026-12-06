/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

uint32_t r_aes_xor_128(uint32_t dst, uint32_t src1, uint32_t src2,
                       uint32_t count)
{
    uint32_t offset = (count - UINT32_C(1)) & UINT32_C(0xff);

    while (offset < UINT32_C(0x80)) {
        uint8_t a = *(const volatile uint8_t *)(uintptr_t)(src1 + offset);
        uint8_t b = *(const volatile uint8_t *)(uintptr_t)(src2 + offset);
        *(volatile uint8_t *)(uintptr_t)(dst + offset) = (uint8_t)(a ^ b);
        --offset;
    }

    return dst;
}
