/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>

#include "net80211/nvs.h"

/* Use alternate C names so the compiler preserves the external calls. */
extern void *nvs_memset(void *, int, size_t) __asm__("memset");
extern int nvs_memcmp(const void *, const void *, size_t) __asm__("memcmp");

/* An erased (all 0xff) SoftAP password becomes empty. */
int wifi_nvs_validate_ap_password(void)
{
    uint8_t erased[64];

    nvs_memset(erased, 255, sizeof erased);
    uint8_t *password = g_wifi_nvs->ap_passwd;

    if (nvs_memcmp(password, erased, sizeof erased) == 0)
        nvs_memset(password, 0, sizeof erased);

    return 0;
}
