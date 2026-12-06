/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>
#include "net80211/ic.h"
#include "net80211/nvs.h"
#include "net80211/config.h"

extern struct wifi_nvs *wifi_nvs_get(void);
extern int wifi_nvs_set(uint32_t, uint32_t, uint8_t);
extern int wifi_nvs_commit(void);

int wifi_station_save_ap_channel(uint8_t channel)
{
    struct wifi_nvs *nvs = wifi_nvs_get();
    nvs->sta_chan = channel;
    uint8_t ap_index = nvs->sta_apsw[1];
    int ret = wifi_nvs_set(WIFI_NVS_ITEM_STA_CHAN, channel, g_ic.storage == 0);
    if (ret != 0)
        return ret;
    /* the current saved-AP record's channel (struct wifi_nvs_saved_ap) */
    nvs->sta_apinfo[offsetof(struct wifi_nvs_saved_ap, channel) +
                    sizeof(struct wifi_nvs_saved_ap) * ap_index] = channel;
    ret = wifi_nvs_set(WIFI_NVS_ITEM_STA_APINFO, (uint32_t)(uintptr_t)nvs->sta_apinfo,
                       g_ic.storage == 0);
    if (ret != 0)
        return ret;
    return wifi_nvs_commit();
}
