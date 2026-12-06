/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

uint32_t rw_bch_gen(uint32_t input, uint32_t low_addr, uint32_t high_addr)
{
    uint32_t prefix = (input & UINT32_C(0x00800000))
                    ? UINT32_C(0x13000000) : UINT32_C(0x2c000000);
    uint32_t high = (((input & UINT32_C(0x00ffffff)) | prefix) << 2)
                  ^ UINT32_C(0x83848d94);
    uint32_t low = 0;
    uint32_t poly_high = UINT32_C(0xb0ae27b5);
    uint32_t poly_low = UINT32_C(0x20000000);

    for (uint32_t bit = UINT32_C(0x80000000); ; bit >>= 1) {
        if (high & bit) {
            high ^= poly_high;
            low ^= poly_low;
        }

        if (bit == UINT32_C(4))
            break;

        poly_low = (poly_low >> 1) | (poly_high << 31);
        poly_high >>= 1;
    }

    *(volatile uint32_t *)(uintptr_t)low_addr = low ^ UINT32_C(0xbbcc54fc);
    *(volatile uint32_t *)(uintptr_t)high_addr = (high & UINT32_C(3)) ^ UINT32_C(2);
    return poly_high;
}
