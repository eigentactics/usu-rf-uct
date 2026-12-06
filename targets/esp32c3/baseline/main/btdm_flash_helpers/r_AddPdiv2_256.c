/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>

extern unsigned char bigHexP256[];
extern void r_SubtractBigHex256(const void *, const void *, void *);

/* Keep the external call even when the compiler can inline a 34-byte copy. */
extern void *copy_bighex_limbs(void *, const void *, size_t) __asm__("memcpy");

typedef uint16_t alias_u16 __attribute__((__may_alias__));
typedef uint32_t alias_u32 __attribute__((__may_alias__));

static uint32_t load_limb(const unsigned char *p, unsigned i)
{
    return *(const alias_u16 *)(p + 2u * i);
}

static void store_limb(unsigned char *p, unsigned i, uint32_t v)
{
    *(alias_u16 *)(p + 2u * i) = (uint16_t)v;
}

uint32_t r_AddPdiv2_256(void *value)
{
    unsigned char *x = value;
    const unsigned char *p = bigHexP256;
    uint32_t result;

    if (*(const alias_u32 *)(x + 40) == 0) {
        uint32_t carry = 0;
        for (unsigned i = 17; i != 0;) {
            --i;
            uint32_t sum = load_limb(p, i) + load_limb(x, i) + carry;
            store_limb(x, i, sum);
            carry = sum >> 16;
        }
        result = UINT32_MAX - 1u;
    } else {
        uint32_t x_len = *(const alias_u32 *)(x + 36);
        uint32_t p_len = *(const alias_u32 *)(p + 36);
        int greater = x_len > p_len;

        if (x_len == p_len) {
            for (uint32_t i = 17u - x_len; i < 17u; ++i) {
                uint32_t p_limb = load_limb(p, i);
                uint32_t x_limb = load_limb(x, i);
                if (x_limb != p_limb) {
                    greater = x_limb > p_limb;
                    break;
                }
            }
        }

        if (greater) {
            uint32_t borrow = 0;
            for (unsigned i = 17; i != 0;) {
                --i;
                result = load_limb(x, i);
                uint32_t subtrahend = load_limb(p, i) + borrow;
                store_limb(x, i, result - subtrahend);
                borrow = result < subtrahend;
            }
        } else {
            _Alignas(uint32_t) unsigned char tmp[44];
            r_SubtractBigHex256(p, x, tmp);
            result = (uint32_t)(uintptr_t)copy_bighex_limbs(x, tmp, 34);
            *(alias_u32 *)(x + 40) = 0;
        }
    }

    uint32_t low_bit = 0;
    for (unsigned i = 0; i < 17; ++i) {
        uint32_t v = (low_bit << 16) | load_limb(x, i);
        store_limb(x, i, v >> 1);
        low_bit = v & 1u;
    }

    unsigned first = 0;
    while (first < 17 && load_limb(x, first) == 0)
        ++first;
    *(alias_u32 *)(x + 36) = 17u - first;

    return result;
}
