/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

static uint32_t load_le16(const unsigned char *p)
{
    return (uint32_t)p[0] | ((uint32_t)p[1] << 8);
}

static void store_le32(unsigned char *p, uint32_t value)
{
    p[0] = (unsigned char)value;
    p[1] = (unsigned char)(value >> 8);
    p[2] = (unsigned char)(value >> 16);
    p[3] = (unsigned char)(value >> 24);
}

uint32_t r_AddBigHex256(uint32_t a, uint32_t b, void *out)
{
    const unsigned char *lhs = (const unsigned char *)(uintptr_t)a;
    const unsigned char *rhs = (const unsigned char *)(uintptr_t)b;
    unsigned char *dst = out;
    uint32_t carry = 0;

    /* The least significant limb is at byte offset 32. */
    for (int offset = 32; offset >= 0; offset -= 2) {
        uint32_t right = load_le16(rhs + offset);
        uint32_t left = load_le16(lhs + offset);
        uint32_t sum = left + right + carry;

        dst[offset] = (unsigned char)sum;
        dst[offset + 1] = (unsigned char)(sum >> 8);
        carry = sum >> 16;
    }

    uint32_t first = 0;
    while (first < 17 && load_le16(dst + 2 * first) == 0)
        ++first;

    store_le32(dst + 36, 17 - first);
    store_le32(dst + 40, 0);

    return a;
}
