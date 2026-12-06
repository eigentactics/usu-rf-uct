/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include "wapi/crypto_funcs.h"

/* Keep both library calls explicit, even with compiler builtins enabled. */
extern void *wapi_memset(void *, int, size_t) __asm__("memset");
extern void *wapi_memcpy(void *, const void *, size_t) __asm__("memcpy");

void wapi_mk_mic(uint8_t *, uint8_t *, uint8_t *, uint8_t *)
    __asm__("wapi_mk_mic.constprop.0.isra.0");

void wapi_mk_mic(uint8_t *key, uint8_t *data, uint8_t *length_arg,
                 uint8_t *mic)
{
    const uint8_t *fragment = data;
    /* The third argument's RV32 word is a length, not a buffer address. */
    size_t length = (size_t)(uintptr_t)length_arg;
    _Alignas(16) uint8_t digest[32];

    wapi_memset(digest, 0, sizeof digest);

    /* The MIC is the first 20 bytes of HMAC-SHA256. */
    if (wpa_crypto_funcs.hmac_sha256_vector != NULL) {
        (void)wpa_crypto_funcs.hmac_sha256_vector(key, 16, 1, &fragment, &length, digest);
        wapi_memcpy(mic, digest, 20);
    }
}
