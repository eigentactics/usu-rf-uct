/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>
#include <string.h>

#include "net80211/nvs.h"

int wifi_nvs_validate_sta_password(void)
{
    uint8_t erased[64];
    void *(*volatile call_memset)(void *, int, size_t) = memset;
    int (*volatile call_memcmp)(const void *, const void *, size_t) = memcmp;

    call_memset(erased, 255, sizeof erased);

    struct wifi_nvs *const nvs = g_wifi_nvs;
    uint8_t *const password = nvs->sta_pswd;

    /* An erased (all 0xff) password becomes empty and terminated. */
    if (call_memcmp(password, erased, sizeof erased) == 0) {
        call_memset(password, 0, sizeof erased);
        nvs->sta_pswd[64] = 0;
    }

    return 0;
}
