/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include "wapi/crypto_funcs.h"

extern void *copy_tail(void *, const void *, size_t) __asm__("memcpy");

int key_derivation_hmac_sha256(uint8_t *key, uint32_t key_len,
                               uint8_t *data, uint32_t data_len,
                               uint8_t *out, uint32_t out_len)
{
    const uint8_t *input = data;
    size_t input_len = data_len;
    uint32_t offset = 0;
    int result = (int)(intptr_t)key;

    while ((uint32_t)(out_len + 31u) > 62u) {
        esp_hmac_sha256_vector_t hmac = wpa_crypto_funcs.hmac_sha256_vector;
        uint8_t *block = out + offset;

        if (hmac != NULL)
            result = hmac(key, key_len, 1, &input, &input_len, block);

        input = block;
        input_len = 32;
        offset += 32u;
        out_len -= 32u;
    }

    if ((int32_t)out_len > 0) {
        uint8_t digest[32];
        esp_hmac_sha256_vector_t hmac = wpa_crypto_funcs.hmac_sha256_vector;

        if (hmac != NULL)
            (void)hmac(key, key_len, 1, &input, &input_len, digest);

        /* The original also leaves the digest unspecified if hmac is null. */
        result = (int)(intptr_t)copy_tail(out + offset, digest, out_len);
    }

    return result;
}
