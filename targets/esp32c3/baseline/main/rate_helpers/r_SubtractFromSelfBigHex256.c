/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

static uint32_t load_le16(const unsigned char *p)
{
    return (uint32_t)p[0] | ((uint32_t)p[1] << 8);
}

uint32_t r_SubtractFromSelfBigHex256(void *dst, uint32_t src_addr)
{
    unsigned char *d = dst;
    const unsigned char *s = (const unsigned char *)(uintptr_t)src_addr;
    uint32_t borrow = 0;

    for (int offset = 32; offset >= 0; offset -= 2) {
        uint32_t lhs = load_le16(d + offset);
        uint32_t rhs = load_le16(s + offset);
        uint32_t subtrahend = rhs + borrow;
        uint32_t diff = lhs - subtrahend;

        d[offset] = (unsigned char)diff;
        d[offset + 1] = (unsigned char)(diff >> 8);
        borrow = lhs < subtrahend;
    }

    unsigned first = 0;
    while (first < 17 && load_le16(d + 2 * first) == 0)
        ++first;

    d[36] = (unsigned char)(17 - first);
    d[37] = 0;
    d[38] = 0;
    d[39] = 0;

    return (uint32_t)(uintptr_t)dst;
}
