/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include "net80211/ic.h"
#include "net80211/nvs.h"

extern int wifi_nvs_compare_cfg_diff(uint32_t, const void *);
extern int wifi_nvs_set(uint32_t, uint32_t, uint8_t);
extern int wifi_nvs_commit(void);

int wifi_set_bw_nvs(uint32_t iface, uint32_t bandwidth)
{
    uint32_t key;
    uint8_t *field;
    uint32_t value;
    switch (iface) {
    case 0: /* WIFI_IF_STA */
        key = 11; /* "sta.phybw" */
        field = &g_wifi_nvs->sta_phybw;
        break;
    case 1: /* WIFI_IF_AP */
        key = 32; /* "ap.phybw" */
        field = &g_wifi_nvs->ap_phybw;
        break;
    default:
        return wifi_nvs_commit();
    }
    if (*field == bandwidth) {
        if (wifi_nvs_compare_cfg_diff(key, &bandwidth) == 0)
            return wifi_nvs_commit();
        value = bandwidth;
    } else {
        value = (uint8_t)bandwidth;
    }
    *field = (uint8_t)value;
    int result = wifi_nvs_set(key, value, g_ic.storage == 0);
    if (result != 0)
        return result;
    return wifi_nvs_commit();
}
