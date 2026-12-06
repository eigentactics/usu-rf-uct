/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

#include "net80211/nvs.h"

extern void wifi_set_default_ssid(void);

/* A zero or erased SoftAP SSID length word selects the default SSID. */
int wifi_nvs_validate_ap_ssid(void)
{
    const uint8_t *p = g_wifi_nvs->ap_ssid;
    uint32_t value = (uint32_t)p[0]
                   | ((uint32_t)p[1] << 8)
                   | ((uint32_t)p[2] << 16)
                   | ((uint32_t)p[3] << 24);

    if (value == 0 || value == UINT32_MAX)
        wifi_set_default_ssid();

    return 0;
}
