/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include <string.h>

extern void rw_crypto_aes_encrypt_sync(const uint8_t *key,
                                       const uint8_t *input,
                                       uint8_t length,
                                       uint8_t *output);

uint32_t lld_rpa_res(uint32_t key_addr, uint32_t rpa_addr)
{
    const uint8_t *key = (const uint8_t *)(uintptr_t)key_addr;
    const uint8_t *rpa = (const uint8_t *)(uintptr_t)rpa_addr;
    _Alignas(4) uint8_t input[3] = {rpa[3], rpa[4], rpa[5]};
    _Alignas(4) uint8_t output[3] = {0};
    int (*volatile compare)(const void *, const void *, size_t) = memcmp;

    rw_crypto_aes_encrypt_sync(key, input, 3, output);
    return (uint32_t)(compare(output, rpa, 3) == 0);
}
