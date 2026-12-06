/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>
#include <string.h>

#include "net80211/nvs.h"

int wifi_nvs_validate_sta_sae_identifier(void)
{
    uint8_t erased[32];
    uint8_t *identifier;

    /* Keep the library calls from being optimized into inline operations. */
    void *(*volatile call_memset)(void *, int, size_t) = memset;
    int (*volatile call_memcmp)(const void *, const void *, size_t) = memcmp;

    call_memset(erased, 255, sizeof erased);
    identifier = g_wifi_nvs->sta_sae_h2e_id;

    if (call_memcmp(identifier, erased, sizeof erased) == 0)
        call_memset(identifier, 0, sizeof erased);

    return 0;
}
