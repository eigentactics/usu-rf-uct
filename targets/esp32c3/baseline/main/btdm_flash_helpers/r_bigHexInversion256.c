/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>

typedef struct {
    uint16_t limb[17];          /* Most significant limb first. */
    uint32_t length;
    uint32_t sign;
} BigHex256;

_Static_assert(offsetof(BigHex256, length) == 36, "length offset");
_Static_assert(offsetof(BigHex256, sign) == 40, "sign offset");
_Static_assert(sizeof(BigHex256) == 44, "BigHex256 size");

extern BigHex256 bigHexP256;
extern void r_AddPdiv2_256(BigHex256 *);
extern void r_specialModP256(BigHex256 *);
extern void r_SubtractFromSelfBigHex256(BigHex256 *, const BigHex256 *);
extern void r_SubtractFromSelfBigHexSign256(BigHex256 *, const BigHex256 *);

/* Preserve the libc calls rather than letting the compiler inline them. */
extern void *external_memset(void *, int, size_t) __asm__("memset");
extern void *external_memcpy(void *, const void *, size_t) __asm__("memcpy");

typedef uint32_t AliasWord __attribute__((__may_alias__));

static void halve(BigHex256 *n)
{
    uint32_t carry = 0;
    uint32_t first = 0;

    for (uint32_t i = 0; i < 17; ++i) {
        uint32_t w = (carry << 16) | n->limb[i];
        n->limb[i] = (uint16_t)(w >> 1);
        carry = w & 1u;
    }

    while (first < 17 && n->limb[first] == 0)
        ++first;
    n->length = 17u - first;
}

static int compare_limbs(const BigHex256 *a, const BigHex256 *b,
                         uint32_t length)
{
    for (uint32_t i = 17u - length; i < 17; ++i) {
        if (a->limb[i] < b->limb[i])
            return -1;
        if (a->limb[i] > b->limb[i])
            return 1;
    }
    return 0;
}

void *r_bigHexInversion256(void *input, void *output)
{
    BigHex256 u, v, x, y;
    unsigned char *in = input;
    unsigned char *out = output;

    *(AliasWord *)(in + 40) = 0;
    external_memset(x.limb, 0, 32);
    x.sign = 0;
    external_memset(y.limb, 0, 34);
    y.sign = 0;

    external_memcpy(u.limb, input, 34);
    u.length = *(const AliasWord *)(in + 36);
    u.sign = 0;

    external_memcpy(v.limb, bigHexP256.limb, 34);
    v.sign = bigHexP256.sign;
    const uint32_t modulus_length = bigHexP256.length;
    v.length = modulus_length;

    x.limb[16] = 1;
    x.length = 1;
    y.length = 1;

    while (u.length != 0) {
        while ((u.limb[16] & 1u) == 0) {
            halve(&u);
            if ((x.limb[16] & 1u) != 0)
                r_AddPdiv2_256(&x);
            else
                halve(&x);
        }

        while ((v.limb[16] & 1u) == 0) {
            halve(&v);
            if ((y.limb[16] & 1u) != 0)
                r_AddPdiv2_256(&y);
            else
                halve(&y);
        }

        if (u.length > v.length ||
            (u.length == v.length &&
             compare_limbs(&u, &v, u.length) >= 0)) {
            r_SubtractFromSelfBigHex256(&u, &v);
            r_SubtractFromSelfBigHexSign256(&x, &y);
        } else {
            r_SubtractFromSelfBigHex256(&v, &u);
            r_SubtractFromSelfBigHexSign256(&y, &x);
        }
    }

    uint32_t length = y.length;
    uint32_t sign = y.sign;
    void *result;

    if (sign == 0 &&
        (length < modulus_length ||
         (length == modulus_length &&
          compare_limbs(&y, &bigHexP256, modulus_length) < 0))) {
        result = external_memcpy(output, y.limb, 34);
    } else {
        r_specialModP256(&y);
        result = external_memcpy(output, y.limb, 34);
        length = y.length;
        sign = y.sign;
    }

    *(AliasWord *)(out + 36) = length;
    *(AliasWord *)(out + 40) = sign;
    return result;
}
