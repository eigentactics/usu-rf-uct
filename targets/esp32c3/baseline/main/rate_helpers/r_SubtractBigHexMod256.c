/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void **r_modules_funcs_p;
extern uint8_t bigHexP256[];

typedef uint32_t (*binary_result_fn)(void *, void *, uint32_t);
typedef uint32_t (*unary_fn)(void *);
typedef uint32_t (*binary_fn)(void *, void *);

typedef uint32_t alias_u32 __attribute__((__may_alias__));
typedef uint16_t alias_u16 __attribute__((__may_alias__));

static inline uint32_t load_word(const void *p, unsigned offset)
{
    return *(const alias_u32 *)((const unsigned char *)p + offset);
}

static inline void store_word(void *p, unsigned offset, uint32_t value)
{
    *(alias_u32 *)((unsigned char *)p + offset) = value;
}

static inline uint32_t load_limb(const void *p, uint32_t index)
{
    return *(const alias_u16 *)((const unsigned char *)p + 2u * index);
}

/* Equality selects the same subtraction order as a larger first operand. */
static int magnitude_less(const void *first, const void *second)
{
    uint32_t n = load_word(first, 36);
    uint32_t m = load_word(second, 36);

    if (n != m)
        return n < m;

    for (uint32_t i = 17u - n; i <= 16u; ++i) {
        uint32_t b = load_limb(second, i);
        uint32_t a = load_limb(first, i);
        if (a != b)
            return a < b;
    }
    return 0;
}

uint32_t r_SubtractBigHexMod256(void *a, void *b, uint32_t result_addr)
{
    uint32_t a_sign = load_word(a, 40);
    uint32_t b_sign = load_word(b, 40);
    void **table = r_modules_funcs_p;
    void *result = (void *)(uintptr_t)result_addr;
    uint32_t ret;
    int negative;

    if ((a_sign != 0) != (b_sign != 0)) {
        ret = ((binary_result_fn)table[848 / 4])(a, b, result_addr);
        negative = a_sign != 0;
    } else {
        void *first = a_sign ? b : a;
        void *second = a_sign ? a : b;

        negative = magnitude_less(first, second);
        if (negative) {
            void *tmp = first;
            first = second;
            second = tmp;
        }
        ret = ((binary_result_fn)table[940 / 4])(first, second, result_addr);
    }

    if (negative) {
        store_word(result, 40, 1);
        return ((unary_fn)r_modules_funcs_p[856 / 4])(result);
    }

    uint32_t n = load_word(result, 36);
    uint32_t p = load_word(bigHexP256, 36);
    store_word(result, 40, 0);

    if (n < p)
        return ret;

    if (n == p) {
        for (uint32_t i = 17u - n; i <= 16u; ++i) {
            uint32_t modulus_limb = load_limb(bigHexP256, i);
            uint32_t result_limb = load_limb(result, i);
            if (result_limb < modulus_limb)
                return 16u;
            if (result_limb > modulus_limb)
                break;
        }
    }

    return ((binary_fn)r_modules_funcs_p[952 / 4])(result, bigHexP256);
}
