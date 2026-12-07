/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include <string.h>

extern uint8_t bigHexP256[];
extern void **r_modules_funcs_p;

typedef struct {
    uint16_t limb[17];
    uint16_t padding;
    uint32_t count;
    uint32_t sign;
} BigHex256;

typedef void (*UnaryOp)(void *);
typedef void (*BinaryOp)(void *, void *);

static uint16_t load_le16(const uint8_t *p)
{
    return (uint16_t)((uint32_t)p[0] | ((uint32_t)p[1] << 8));
}

static uint32_t load_le32(const uint8_t *p)
{
    return (uint32_t)p[0] | ((uint32_t)p[1] << 8) |
           ((uint32_t)p[2] << 16) | ((uint32_t)p[3] << 24);
}

static void store_le32(uint8_t *p, uint32_t value)
{
    p[0] = (uint8_t)value;
    p[1] = (uint8_t)(value >> 8);
    p[2] = (uint8_t)(value >> 16);
    p[3] = (uint8_t)(value >> 24);
}

static void halve_even(BigHex256 *x)
{
    uint32_t carry = 0;
    uint32_t i;

    for (i = 0; i < 17; ++i) {
        uint32_t word = (carry << 16) | x->limb[i];
        x->limb[i] = (uint16_t)(word >> 1);
        carry = word & 1u;
    }

    for (i = 0; i < 17 && x->limb[i] == 0; ++i)
        ;
    x->count = 17u - i;
}

static void halve_coefficient(BigHex256 *x)
{
    if (x->limb[16] & 1u)
        ((UnaryOp)r_modules_funcs_p[860 / 4])(x);
    else
        halve_even(x);
}

/* u >= v: retail compares counts, then limbs from the most significant; equal values fall
 * through to the u -= v path, which ends the loop (the last step is always a tie, u == v == 1). */
static int at_least(const BigHex256 *x, const BigHex256 *y)
{
    if (x->count != y->count)
        return x->count > y->count;

    for (uint32_t i = 17u - x->count; i < 17u; ++i) {
        if (x->limb[i] != y->limb[i])
            return x->limb[i] > y->limb[i];
    }
    return 1;
}

static int needs_normalization(const BigHex256 *x)
{
    if (x->sign != 0)
        return 1;

    uint32_t prime_count = load_le32(bigHexP256 + 36);
    if (x->count != prime_count)
        return x->count > prime_count;

    for (uint32_t i = 17u - prime_count; i < 17u; ++i) {
        uint16_t p = load_le16(bigHexP256 + 2u * i);
        if (x->limb[i] != p)
            return x->limb[i] > p;
    }
    return 1;
}

uint32_t r_bigHexInversion256(void *input, uint32_t output)
{
    uint8_t *src = input;
    uint8_t *dst = (uint8_t *)(uintptr_t)output;
    BigHex256 u, v, a, b;
    void *result;
    uint32_t count, sign;

    /* Keep the library calls even when their sizes are compile-time constants. */
    void *(*volatile call_memset)(void *, int, size_t) = memset;
    void *(*volatile call_memcpy)(void *, const void *, size_t) = memcpy;

    store_le32(src + 40, 0);
    call_memset(a.limb, 0, 32);
    a.sign = 0;
    call_memset(b.limb, 0, 34);
    b.sign = 0;

    call_memcpy(u.limb, src, 34);
    u.count = load_le32(src + 36);
    u.sign = 0;
    call_memcpy(v.limb, bigHexP256, 34);
    v.count = load_le32(bigHexP256 + 36);
    v.sign = load_le32(bigHexP256 + 40);

    a.limb[16] = 1;
    a.count = 1;
    b.count = 1;

    while (u.count != 0) {
        while ((u.limb[16] & 1u) == 0) {
            halve_even(&u);
            halve_coefficient(&a);
        }

        while ((v.limb[16] & 1u) == 0) {
            halve_even(&v);
            halve_coefficient(&b);
        }

        if (at_least(&u, &v)) {
            ((BinaryOp)r_modules_funcs_p[952 / 4])(&u, &v);
            ((BinaryOp)r_modules_funcs_p[956 / 4])(&a, &b);
        } else {
            ((BinaryOp)r_modules_funcs_p[952 / 4])(&v, &u);
            ((BinaryOp)r_modules_funcs_p[956 / 4])(&b, &a);
        }
    }

    if (needs_normalization(&b)) {
        ((UnaryOp)r_modules_funcs_p[936 / 4])(&b);
        result = call_memcpy(dst, b.limb, 34);
        count = b.count;
        sign = b.sign;
    } else {
        count = b.count;
        sign = 0;
        result = call_memcpy(dst, b.limb, 34);
    }

    store_le32(dst + 36, count);
    store_le32(dst + 40, sign);
    return (uint32_t)(uintptr_t)result;
}
