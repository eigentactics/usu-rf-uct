/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>
#include <string.h>

extern void **r_modules_funcs_p;

typedef uint32_t (*subtract_fn)(void *, void *, void *);

static uint32_t load_le16(const unsigned char *p)
{
    return (uint32_t)p[0] | ((uint32_t)p[1] << 8);
}

static uint32_t load_le32(const unsigned char *p)
{
    return load_le16(p) | (load_le16(p + 2) << 16);
}

static void store_le16(unsigned char *p, uint32_t value)
{
    p[0] = (unsigned char)value;
    p[1] = (unsigned char)(value >> 8);
}

static void store_le32(unsigned char *p, uint32_t value)
{
    store_le16(p, value);
    store_le16(p + 2, value >> 16);
}

uint32_t r_SubtractBigHexUint32_256(void *input, uint32_t value, void *output)
{
    unsigned char *src = input;
    unsigned char *dst = output;
    void *(*volatile call_memset)(void *, int, size_t) = memset;
    uint32_t low;
    uint32_t value_low = (uint16_t)value;

    call_memset(dst, 0, 34);
    low = load_le16(src + 32);
    store_le32(dst + 36, 0);
    store_le32(dst + 40, 0);

    if (low >= value) {
        void *(*volatile call_memcpy)(void *, const void *, size_t) = memcpy;
        void *result = call_memcpy(dst, src, 34);

        store_le32(dst + 36, load_le32(src + 36));
        store_le32(dst + 40, load_le32(src + 40));
        store_le16(dst + 32, load_le16(src + 32) - value_low);
        return (uint32_t)(uintptr_t)result;
    }

    _Alignas(uint32_t) unsigned char operand[44];
    call_memset(operand, 0, 32);
    store_le32(operand + 36, 1);
    store_le32(operand + 40, 0);
    store_le16(operand + 32, value_low);

    return ((subtract_fn)r_modules_funcs_p[944 / 4])(src, operand, dst);
}
