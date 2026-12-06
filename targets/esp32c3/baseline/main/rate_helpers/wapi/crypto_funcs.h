/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
/*
 * wpa_crypto_funcs, the crypto callback table ESP-IDF's wpa_supplicant
 * registers for the Wi-Fi blobs. Layout and member names copied from
 * ESP-IDF v6.1.1 components/esp_wifi/include/esp_wifi_crypto_types.h
 * (wpa_crypto_funcs_t). libwapi.a calls hmac_sha256_vector (+0x08);
 * libespnow.a calls aes_128_encrypt/aes_128_decrypt (+0x10/+0x14).
 */
#ifndef WAPI_CRYPTO_FUNCS_H
#define WAPI_CRYPTO_FUNCS_H

#include <stddef.h>
#include <stdint.h>

typedef int (*esp_hmac_sha256_vector_t)(const uint8_t *key, size_t key_len, size_t num_elem,
                                        const uint8_t *addr[], const size_t *len, uint8_t *mac);

struct wpa_crypto_funcs {
    uint32_t size;
    uint32_t version;
    esp_hmac_sha256_vector_t hmac_sha256_vector;
    void *pbkdf2_sha1;
    int (*aes_128_encrypt)(const uint8_t *key, const uint8_t *iv, uint8_t *data, size_t data_len);
    int (*aes_128_decrypt)(const uint8_t *key, const uint8_t *iv, uint8_t *data, size_t data_len);
    void *omac1_aes_128;
    void *ccmp_decrypt;
    void *ccmp_encrypt;
    void *aes_gmac;
    void *sha256_vector;
    void *aes_wrap;
    void *aes_unwrap;
};

_Static_assert(offsetof(struct wpa_crypto_funcs, hmac_sha256_vector) == 0x08, "hmac_sha256_vector");
_Static_assert(offsetof(struct wpa_crypto_funcs, aes_128_encrypt) == 0x10, "aes_128_encrypt");
_Static_assert(offsetof(struct wpa_crypto_funcs, aes_128_decrypt) == 0x14, "aes_128_decrypt");
_Static_assert(sizeof(struct wpa_crypto_funcs) == 0x34, "wpa_crypto_funcs_t");

extern struct wpa_crypto_funcs wpa_crypto_funcs;

#endif
