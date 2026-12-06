/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

static uint32_t load_le16(const unsigned char *p)
{
    return (uint32_t)p[0] | ((uint32_t)p[1] << 8);
}

uint32_t r_SubtractBigHex256(uint32_t lhs_addr, uint32_t rhs_addr, void *out)
{
    const unsigned char *lhs = (const unsigned char *)(uintptr_t)lhs_addr;
    const unsigned char *rhs = (const unsigned char *)(uintptr_t)rhs_addr;
    unsigned char *dst = (unsigned char *)out;
    uint32_t borrow = 0;

    for (int offset = 32; offset >= 0; offset -= 2) {
        uint32_t subtrahend = load_le16(rhs + offset) + borrow;
        uint32_t minuend = load_le16(lhs + offset);
        uint32_t difference = minuend - subtrahend;

        borrow = minuend < subtrahend;
        dst[offset] = (unsigned char)difference;
        dst[offset + 1] = (unsigned char)(difference >> 8);
    }

    uint32_t first = 0;
    while (first < 17 && load_le16(dst + 2 * first) == 0)
        ++first;

    dst[36] = (unsigned char)(17 - first);
    dst[37] = 0;
    dst[38] = 0;
    dst[39] = 0;

    return lhs_addr;
}
