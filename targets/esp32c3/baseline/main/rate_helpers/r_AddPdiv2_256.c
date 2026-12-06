/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>
#include <string.h>

extern uint8_t bigHexP256[];
extern void **r_modules_funcs_p;

static uint32_t load16le(const unsigned char *p)
{
    return (uint32_t)p[0] | ((uint32_t)p[1] << 8);
}

static uint32_t load32le(const unsigned char *p)
{
    return load16le(p) | (load16le(p + 2) << 16);
}

static void store16le(unsigned char *p, uint32_t value)
{
    p[0] = (unsigned char)value;
    p[1] = (unsigned char)(value >> 8);
}

static void store32le(unsigned char *p, uint32_t value)
{
    store16le(p, value);
    store16le(p + 2, value >> 16);
}

uint32_t r_AddPdiv2_256(void *arg)
{
    unsigned char *x = arg;
    const unsigned char *p = bigHexP256;
    uint32_t result;

    if (load32le(x + 40) == 0) {
        uint32_t carry = 0;

        for (int offset = 32; offset >= 0; offset -= 2) {
            uint32_t sum = load16le(x + offset) +
                           load16le(p + offset) + carry;
            store16le(x + offset, sum);
            carry = sum >> 16;
        }
        result = UINT32_MAX - 1u;
    } else {
        uint32_t x_count = load32le(x + 36);
        uint32_t p_count = load32le(p + 36);
        int x_less = x_count < p_count;

        if (x_count == p_count) {
            /* Equal values take the subtract-call path in retail (the limb loop
               falls through to it). */
            x_less = 1;
            for (uint32_t i = 17u - x_count; i < 17u; ++i) {
                uint32_t x_limb = load16le(x + 2u * i);
                uint32_t p_limb = load16le(p + 2u * i);

                if (x_limb != p_limb) {
                    x_less = x_limb < p_limb;
                    break;
                }
            }
        }

        if (x_less) {
            typedef void (*subtract_fn)(const void *, const void *, void *);
            uint32_t temp[13];
            subtract_fn subtract = (subtract_fn)r_modules_funcs_p[235];
            void *(*volatile copy)(void *, const void *, size_t) = memcpy;

            subtract(p, x, temp);
            result = (uint32_t)(uintptr_t)copy(x, temp, 34);
            store32le(x + 40, 0);
        } else {
            uint32_t borrow = 0;
            uint32_t x_limb = 0;

            for (int offset = 32; offset >= 0; offset -= 2) {
                x_limb = load16le(x + offset);
                uint32_t subtrahend = load16le(p + offset) + borrow;
                store16le(x + offset, x_limb - subtrahend);
                borrow = x_limb < subtrahend;
            }
            result = x_limb;
        }
    }

    uint32_t low_bit = 0;
    for (unsigned i = 0; i < 17; ++i) {
        uint32_t limb = load16le(x + 2u * i);
        store16le(x + 2u * i, (limb >> 1) | (low_bit << 15));
        low_bit = limb & 1u;
    }

    unsigned first = 0;
    while (first < 17 && load16le(x + 2u * first) == 0)
        ++first;
    store32le(x + 36, 17u - first);

    return result;
}
