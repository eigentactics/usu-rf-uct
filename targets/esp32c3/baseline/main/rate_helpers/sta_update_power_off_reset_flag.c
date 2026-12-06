/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>
#include "net80211/config.h"
#include "net80211/ic.h"
#include "net80211/nvs.h"
#include "net80211/vap.h"

extern struct wifi_nvs *wifi_nvs_get(void);
extern int wifi_nvs_compare_cfg_diff(uint32_t, void *);
extern int wifi_nvs_set(uint32_t, uint32_t, uint32_t);
extern int wifi_nvs_commit(void);

int sta_update_power_off_reset_flag(uint32_t reason)
{
    struct wifi_nvs *nvs = wifi_nvs_get();
    uint8_t flag;

    switch (reason) {
    case NET80211_S_INIT:
        flag = 0;
        break;
    case NET80211_S_AUTH:
    case NET80211_S_ASSOC:
    case NET80211_S_RUN:
        flag = 1;
        break;
    default:
        return 0;
    }

    if (wifi_nvs_compare_cfg_diff(WIFI_NVS_ITEM_STA_PWR_RESET, &flag) == 0)
        return 0;

    uint8_t value = flag;
    uint32_t set_arg = (g_ic.storage == 0);
    nvs->sta_pwr_reset = value;

    int result = wifi_nvs_set(WIFI_NVS_ITEM_STA_PWR_RESET, value, set_arg);
    if (result != 0)
        return result;

    return wifi_nvs_commit();
}
