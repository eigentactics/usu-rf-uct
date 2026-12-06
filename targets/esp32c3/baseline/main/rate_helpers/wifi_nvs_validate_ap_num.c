/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

#include "net80211/config.h"
#include "net80211/nvs.h"

int wifi_nvs_validate_ap_num(void)
{
    struct wifi_nvs *nvs = g_wifi_nvs;

    /* sta.apsw[0]: saved APs in sta_apinfo, which has room for five. */
    if (nvs->sta_apsw[0] > WIFI_NVS_SAVED_AP_NUM)
        nvs->sta_apsw[0] = WIFI_NVS_SAVED_AP_NUM;

    return 0;
}
