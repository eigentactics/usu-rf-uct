/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

static inline void store_le16(unsigned char *p, uint16_t value)
{
    p[0] = (unsigned char)value;
    p[1] = (unsigned char)(value >> 8);
}

static inline void store_le32(unsigned char *p, uint32_t value)
{
    p[0] = (unsigned char)value;
    p[1] = (unsigned char)(value >> 8);
    p[2] = (unsigned char)(value >> 16);
    p[3] = (unsigned char)(value >> 24);
}

uint32_t r_MultiplyByU16ModP256(uint32_t value, void *out)
{
    unsigned char *p = out;
    uint16_t minus_one = (uint16_t)(value - UINT32_C(1));
    uint16_t negated = (uint16_t)(UINT32_C(0) - value);

    store_le16(p + 0, minus_one);
    store_le16(p + 20, minus_one);
    store_le16(p + 2, UINT16_MAX);
    store_le16(p + 4, negated);
    store_le16(p + 6, 0);
    store_le16(p + 8, (uint16_t)value);
    store_le16(p + 10, 0);
    store_le32(p + 12, 0);
    store_le32(p + 16, 0);
    store_le16(p + 22, UINT16_MAX);
    store_le32(p + 24, UINT32_MAX);
    store_le32(p + 28, UINT32_MAX);
    store_le16(p + 32, negated);
    /* Bytes 34 and 35 are left unchanged. */
    store_le32(p + 40, 0);
    store_le32(p + 36, UINT32_C(16) + (minus_one != 0));

    return value;
}
