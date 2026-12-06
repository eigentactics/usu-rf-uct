/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include "net80211/config.h"
#include "net80211/ic.h"
#include "net80211/nvs.h"

extern void wifi_nvs_set(uint32_t, void *, uint32_t);
extern void wifi_nvs_commit(void);

int esp_wifi_sta_update_ap_info_internal(void)
{
    /* Item 13 is "sta.apinfo"; persist it unless storage is WIFI_STORAGE_RAM. */
    uint32_t to_flash = (g_ic.storage == 0);
    wifi_nvs_set(WIFI_NVS_ITEM_STA_APINFO, g_wifi_nvs->sta_apinfo, to_flash);
    wifi_nvs_commit();
    return 0;
}
