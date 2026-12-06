/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>
#include <string.h>

extern uint8_t veryBigHexP256[];
extern void **r_modules_funcs_p;

typedef struct {
    uint16_t limb[17];
    uint16_t padding;
    uint32_t length;
    uint32_t sign;
} P256Work;

typedef struct {
    P256Work work;
    uint16_t product[34];
    uint32_t product_length;
    uint32_t product_sign;
} P256Frame;

static uint32_t p256_load16(const unsigned char *p)
{
    return (uint32_t)p[0] | ((uint32_t)p[1] << 8);
}

static uint32_t p256_load32(const unsigned char *p)
{
    return p256_load16(p) | (p256_load16(p + 2) << 16);
}

static void p256_store32(unsigned char *p, uint32_t value)
{
    p[0] = (unsigned char)value;
    p[1] = (unsigned char)(value >> 8);
    p[2] = (unsigned char)(value >> 16);
    p[3] = (unsigned char)(value >> 24);
}

static unsigned p256_leading_zeros(const uint16_t *limbs, unsigned count)
{
    unsigned i = 0;
    while (i < count && limbs[i] == 0)
        ++i;
    return i;
}

uint32_t r_MultiplyBigHexModP256(uint32_t a, uint32_t b, void *out)
{
    const unsigned char *lhs = (const unsigned char *)(uintptr_t)a;
    const unsigned char *rhs = (const unsigned char *)(uintptr_t)b;
    unsigned char *dst = out;
    P256Frame frame;
    unsigned first, start, next;
    uint32_t modulus_length;
    int at_least_modulus;
    void *result;

    /* Keep the external calls, including the overlapping window copy. */
    void *(*volatile clear_bytes)(void *, int, size_t) = memset;
    void *(*volatile copy_bytes)(void *, const void *, size_t) = memcpy;

    clear_bytes(frame.product, 0, 68);

    for (int i = 16; i >= 0; --i) {
        uint32_t x = p256_load16(lhs + 2 * i);
        uint32_t carry = 0;

        for (int j = 16; j >= 0; --j) {
            unsigned k = (unsigned)(i + j + 1);
            uint32_t sum = x * p256_load16(rhs + 2 * j)
                         + frame.product[k] + carry;
            frame.product[k] = (uint16_t)sum;
            carry = sum >> 16;
        }
    }

    first = p256_leading_zeros(frame.product, 34);
    frame.product_length = 34 - first;
    frame.product_sign = p256_load32(lhs + 40) != p256_load32(rhs + 40);

    start = 0;
    while (frame.product[start] == 0 && start != 17)
        ++start;

    frame.work.sign = frame.product_sign;
    modulus_length = p256_load32(veryBigHexP256 + 68);
    at_least_modulus = frame.product_length >= modulus_length;

    if (frame.product_length == modulus_length) {
        for (unsigned i = first; i < 34; ++i) {
            uint32_t m = p256_load16(veryBigHexP256 + 2 * i);
            if (frame.product[i] != m) {
                at_least_modulus = frame.product[i] > m;
                break;
            }
        }
    }

    if (at_least_modulus) {
        while (frame.product[start] == 0)
            ++start;
    }

    copy_bytes(frame.work.limb, frame.product + start, 34);
    next = start + 17;

    for (;;) {
        void (*reduce)(void *);

        frame.work.length = 17 - p256_leading_zeros(frame.work.limb, 17);
        reduce = (void (*)(void *))r_modules_funcs_p[936 / 4];
        reduce(&frame.work);

        if (next > 33)
            break;

        copy_bytes(frame.work.limb, frame.work.limb + 1, 32);
        frame.work.limb[16] = frame.product[next++];
    }

    result = copy_bytes(dst, frame.work.limb, 34);
    p256_store32(dst + 36, frame.work.length);
    p256_store32(dst + 40, frame.work.sign);
    return (uint32_t)(uintptr_t)result;
}
