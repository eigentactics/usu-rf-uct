/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

typedef uint16_t limb_t __attribute__((__may_alias__));
typedef uint32_t count_t __attribute__((__may_alias__));

uint32_t r_Add2SelfBigHex256(uint32_t dst, uint32_t src)
{
    volatile limb_t *d = (volatile limb_t *)(uintptr_t)dst;
    const volatile limb_t *s = (const volatile limb_t *)(uintptr_t)src;
    uint32_t carry = 0;

    /* Limb 16 is the least significant of the 17 limbs. */
    for (int i = 16; i >= 0; --i) {
        uint32_t rhs = s[i];
        uint32_t lhs = d[i];
        uint32_t sum = lhs + rhs + carry;
        d[i] = (uint16_t)sum;
        carry = sum >> 16;
    }

    unsigned first = 0;
    while (first < 17 && d[first] == 0)
        ++first;

    *(volatile count_t *)((uintptr_t)dst + 36u) = 17u - first;
    return dst;
}
