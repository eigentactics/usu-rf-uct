/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void **r_modules_funcs_p;
extern uint8_t bigHexP256[];

typedef void (*add256_fn)(uint32_t, uint32_t, void *);
typedef uint32_t (*reduce_carry_fn)(void *);
typedef uint32_t (*subtract_fn)(void *, const void *);

static uint32_t load_le16(const unsigned char *p)
{
    return (uint32_t)p[0] | ((uint32_t)p[1] << 8);
}

static uint32_t load_le32(const unsigned char *p)
{
    return load_le16(p) | (load_le16(p + 2) << 16);
}

uint32_t r_AddBigHexModP256(uint32_t x, uint32_t y, void *out)
{
    const unsigned char *sum = out;
    const unsigned char *mod = bigHexP256;

    ((add256_fn)r_modules_funcs_p[848u / 4u])(x, y, out);

    if (load_le32(sum + 40) != 0)
        return ((reduce_carry_fn)r_modules_funcs_p[856u / 4u])(out);

    uint32_t sum_len = load_le32(sum + 36);
    uint32_t mod_len = load_le32(mod + 36);

    if (sum_len < mod_len)
        return (uint32_t)(uintptr_t)bigHexP256;

    if (sum_len == mod_len) {
        for (uint32_t i = 17u - sum_len; i <= 16u; ++i) {
            uint32_t s = load_le16(sum + 2u * i);
            uint32_t p = load_le16(mod + 2u * i);

            if (s < p)
                return (uint32_t)(uintptr_t)bigHexP256;
            if (s > p)
                break;
        }
    }

    return ((subtract_fn)r_modules_funcs_p[952u / 4u])(out, bigHexP256);
}
