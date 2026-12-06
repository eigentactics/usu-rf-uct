/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>
#include <string.h>

extern void *gWapiSm;
extern int hexstr2bin(const char *, uint8_t *, size_t);
extern int key_derivation_hmac_sha256(const uint8_t *, size_t,
                                     const uint8_t *, size_t,
                                     uint8_t *, size_t);
extern void wifi_log(unsigned, unsigned, unsigned, const char *, ...);

int wapi_derive_base_key(uint8_t *key, uint8_t *hex_mode)
{
    static const uint8_t label[] =
        "preshared key expansion for authentication and key negotiation";
    uint8_t *sm = gWapiSm;
    uint8_t decoded[128];
    size_t key_len;
    int result;

    if (sm == NULL)
        return (int)(intptr_t)key;

    key_len = strlen((const char *)key);

    if (hex_mode != NULL) {
        memset(decoded, 0, sizeof decoded);
        if (hexstr2bin((const char *)key, decoded, key_len) != 0)
            wifi_log(1, 4, 1, "WAPI: hexstr2bin() failed!\n");
        key = decoded;
        key_len = (size_t)((int32_t)key_len >> 1);
    }

    result = key_derivation_hmac_sha256(key, key_len, label, sizeof label - 1,
                                        sm + 304, 16);
    *(uint32_t *)(sm + 4) = 2;
    return result;
}
