/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include <string.h>

extern void **r_modules_funcs_p;

typedef uint32_t (*binary_op)(void *, void *);
typedef void (*subtract_op)(void *, void *, void *);

static uint32_t load_u32_le(const unsigned char *p)
{
    return (uint32_t)p[0]
         | ((uint32_t)p[1] << 8)
         | ((uint32_t)p[2] << 16)
         | ((uint32_t)p[3] << 24);
}

static uint32_t load_u16_le(const unsigned char *p)
{
    return (uint32_t)p[0] | ((uint32_t)p[1] << 8);
}

static void store_u32_le(unsigned char *p, uint32_t value)
{
    p[0] = (unsigned char)value;
    p[1] = (unsigned char)(value >> 8);
    p[2] = (unsigned char)(value >> 16);
    p[3] = (unsigned char)(value >> 24);
}

uint32_t r_SubtractFromSelfBigHexSign256(void *lhs, void *rhs)
{
    unsigned char *a = lhs;
    const unsigned char *b = rhs;
    uint32_t a_sign = load_u32_le(a + 40);
    uint32_t b_sign = load_u32_le(b + 40);
    void **modules = r_modules_funcs_p;

    if ((a_sign != 0) != (b_sign != 0))
        return ((binary_op)modules[844 / 4])(lhs, rhs);

    uint32_t a_len = load_u32_le(a + 36);
    uint32_t b_len = load_u32_le(b + 36);
    int cmp = (a_len > b_len) - (a_len < b_len);

    if (cmp == 0) {
        for (uint32_t i = 17u - a_len; i <= 16u; ++i) {
            uint32_t x = load_u16_le(a + 2u * i);
            uint32_t y = load_u16_le(b + 2u * i);
            if (x != y) {
                cmp = x > y ? 1 : -1;
                break;
            }
        }
    }

    if (cmp > 0 || (cmp == 0 && a_sign == 0))
        return ((binary_op)modules[952 / 4])(lhs, rhs);

    _Alignas(4) unsigned char tmp[44];
    ((subtract_op)modules[940 / 4])(rhs, lhs, tmp);

    void *(*volatile copy)(void *, const void *, size_t) = memcpy;
    void *result = copy(lhs, tmp, 34);
    uint32_t length = load_u32_le(tmp + 36);

    if (a_sign == 0) {
        store_u32_le(a + 36, length);
        store_u32_le(a + 40, 1);
    } else {
        store_u32_le(a + 40, 0);
        store_u32_le(a + 36, length);
    }

    return (uint32_t)(uintptr_t)result;
}
