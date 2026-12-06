/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include <stdio.h>
#include <string.h>

#include <stddef.h>

#include "net80211/nvs.h"

/* g_wifi_nvs->ap_ssid: 4-byte length word, then the SSID. */
#define AP_SSID offsetof(struct wifi_nvs, ap_ssid)

typedef uint32_t nvs_word_t __attribute__((__may_alias__));

/* Keep these as calls to the original external symbols. */
extern __typeof__(memset) nvs_memset __asm__("memset");
extern __typeof__(sprintf) nvs_sprintf __asm__("sprintf");

/*
 * Give the SoftAP the default SSID "ESP_" + mac[3..5] unless NVS already
 * holds one (length word neither 0 nor erased).
 */
void ieee80211_nvs_set_default_ssid(const uint8_t *mac)
{
    if (mac == NULL)
        return;

    uint8_t *nvs = (uint8_t *)g_wifi_nvs;
    uint32_t len = *(const nvs_word_t *)(nvs + AP_SSID);

    if (len + UINT32_C(1) > UINT32_C(1))
        return;

    nvs_memset(nvs + AP_SSID, 0, sizeof g_wifi_nvs->ap_ssid);

    unsigned last = mac[5];
    unsigned middle = mac[4];
    unsigned first = mac[3];
    nvs_sprintf((char *)(nvs + AP_SSID + 4), "ESP_%02X%02X%02X",
                first, middle, last);

    *(nvs_word_t *)((uint8_t *)g_wifi_nvs + AP_SSID) = UINT32_C(10);
}
