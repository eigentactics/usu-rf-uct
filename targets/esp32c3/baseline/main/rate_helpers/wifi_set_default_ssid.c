/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include <stdio.h>
#include <string.h>

#include "net80211/ic.h"
#include "net80211/nvs.h"

/* Default SoftAP SSID: "ESP_" and the last three SoftAP MAC bytes. */
void wifi_set_default_ssid(void)
{
    uint8_t *nvs = g_wifi_nvs->ap_ssid;  /* 4-byte length, then the SSID */

    /* Keep both library calls even when compiler builtins are enabled. */
    void *(*volatile clear)(void *, int, size_t) = memset;
    int (*volatile format)(char *, const char *, ...) = sprintf;

    clear(nvs, 0, sizeof g_wifi_nvs->ap_ssid);

    unsigned b2 = g_ic.ap_mac[5];
    unsigned b1 = g_ic.ap_mac[4];
    unsigned b0 = g_ic.ap_mac[3];
    format((char *)(nvs + 4), "ESP_%02X%02X%02X", b0, b1, b2);

    /* Reload the pointer and store the length as a little-endian word. */
    nvs = g_wifi_nvs->ap_ssid;
    nvs[0] = 10;
    nvs[1] = 0;
    nvs[2] = 0;
    nvs[3] = 0;
}
