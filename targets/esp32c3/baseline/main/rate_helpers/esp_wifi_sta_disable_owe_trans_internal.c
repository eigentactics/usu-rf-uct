/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include "net80211/ic.h"
#include "net80211/nvs.h"

extern void wifi_log(unsigned, unsigned, unsigned, const char *, ...);

void esp_wifi_sta_disable_owe_trans_internal(void)
{
    struct wifi_nvs *nvs = g_wifi_nvs;
    if (nvs->sta_trans_d != 0) {
        g_ic.sta_owe_trans_disabled = 1;
        /* sta_ssid is { uint32_t len; uint8_t ssid[32]; } */
        wifi_log(1u, 4u, 4u,
                 "OWE transition mode disabled based on AP notification for ssid:%s",
                 (const char *)&nvs->sta_ssid[4]);
    } else {
        wifi_log(1u, 4u, 4u, "Ignore transition disable received");
    }
}
