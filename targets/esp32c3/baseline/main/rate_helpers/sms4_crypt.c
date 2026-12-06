/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern const uint8_t Sbox[256];

static inline uint32_t load_be32(const uint8_t *p)
{
    return ((uint32_t)p[0] << 24) |
           ((uint32_t)p[1] << 16) |
           ((uint32_t)p[2] << 8) |
           (uint32_t)p[3];
}

static inline void store_be32(uint8_t *p, uint32_t x)
{
    p[0] = (uint8_t)(x >> 24);
    p[1] = (uint8_t)(x >> 16);
    p[2] = (uint8_t)(x >> 8);
    p[3] = (uint8_t)x;
}

static inline uint32_t rotl32(uint32_t x, unsigned n)
{
    return (x << n) | (x >> (32u - n));
}

static inline uint32_t sms4_round_transform(uint32_t x)
{
    uint32_t s = ((uint32_t)Sbox[x >> 24] << 24) |
                 ((uint32_t)Sbox[(x >> 16) & 0xffu] << 16) |
                 ((uint32_t)Sbox[(x >> 8) & 0xffu] << 8) |
                 (uint32_t)Sbox[x & 0xffu];

    return s ^ rotl32(s, 2) ^ rotl32(s, 10) ^
           rotl32(s, 18) ^ rotl32(s, 24);
}

void sms4_crypt(uint8_t *input, uint8_t *output, uint32_t *round_keys)
{
    uint32_t x0 = load_be32(input);
    uint32_t x1 = load_be32(input + 4);
    uint32_t x2 = load_be32(input + 8);
    uint32_t x3 = load_be32(input + 12);

    for (unsigned i = 0; i < 32; i += 4) {
        x0 ^= sms4_round_transform(x1 ^ x2 ^ x3 ^ round_keys[i]);
        x1 ^= sms4_round_transform(x2 ^ x3 ^ x0 ^ round_keys[i + 1]);
        x2 ^= sms4_round_transform(x3 ^ x0 ^ x1 ^ round_keys[i + 2]);
        x3 ^= sms4_round_transform(x0 ^ x1 ^ x2 ^ round_keys[i + 3]);
    }

    store_be32(output,      x3);
    store_be32(output + 4,  x2);
    store_be32(output + 8,  x1);
    store_be32(output + 12, x0);
}
