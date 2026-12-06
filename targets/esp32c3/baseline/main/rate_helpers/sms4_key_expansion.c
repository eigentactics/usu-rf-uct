/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern const uint8_t Sbox[256];
extern const uint32_t CK[32];

static uint32_t sms4_load_be32(const uint8_t *p)
{
    return ((uint32_t)p[0] << 24) |
           ((uint32_t)p[1] << 16) |
           ((uint32_t)p[2] << 8) |
           (uint32_t)p[3];
}

static uint32_t sms4_schedule_transform(uint32_t x)
{
    uint32_t b = ((uint32_t)Sbox[x >> 24] << 24) |
                 ((uint32_t)Sbox[(x >> 16) & 0xffu] << 16) |
                 ((uint32_t)Sbox[(x >> 8) & 0xffu] << 8) |
                 (uint32_t)Sbox[x & 0xffu];

    return b ^ ((b << 13) | (b >> 19)) ^ ((b << 23) | (b >> 9));
}

static void sms4_key_expansion_impl(const uint8_t *, uint32_t *, uint32_t)
    __asm__("sms4_key_expansion_impl")
    __attribute__((used, noinline));

static void sms4_key_expansion_impl(const uint8_t *key, uint32_t *rk,
                                    uint32_t mode)
{
    uint32_t k0 = sms4_load_be32(key)      ^ UINT32_C(0xa3b1bac6);
    uint32_t k1 = sms4_load_be32(key + 4)  ^ UINT32_C(0x56aa3350);
    uint32_t k2 = sms4_load_be32(key + 8)  ^ UINT32_C(0x677d9197);
    uint32_t k3 = sms4_load_be32(key + 12) ^ UINT32_C(0xb27022dc);

    for (unsigned i = 0; i < 32; ++i) {
        uint32_t next = k0 ^ sms4_schedule_transform(k1 ^ k2 ^ k3 ^ CK[i]);
        rk[i] = next;
        k0 = k1;
        k1 = k2;
        k2 = k3;
        k3 = next;
    }

    if (mode == 1u) {
        for (unsigned i = 0; i < 16; ++i) {
            uint32_t lo = rk[i];
            rk[i] = rk[31u - i];
            rk[31u - i] = lo;
        }
    }
}

/*
 * The retail entry also consumes a2, which the supplied two-argument
 * prototype does not specify. Forward it unchanged so the reversal
 * decision matches the retail code for the same incoming registers.
 */
__attribute__((naked))
void sms4_key_expansion(uint8_t *, uint32_t *)
{
    __asm__("tail sms4_key_expansion_impl");
}
