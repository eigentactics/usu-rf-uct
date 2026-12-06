/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include "net80211/ic.h"
#include "net80211/nvs.h"
#include "net80211/wifi_defs.h"
#include "net80211/config.h"

extern struct wifi_nvs *wifi_nvs_get(void);
extern int wifi_nvs_set(uint32_t, uint32_t, uint8_t);
extern int wifi_nvs_commit(void);

int wifi_set_auto_connect_process(void *arg)
{
    struct wifi_nvs *nvs = wifi_nvs_get();
    uint8_t requested = ((const uint8_t *)arg)[8];
    if ((g_wifi_nvs->opmode & 0xfdu) != 1u) /* not STA or APSTA */
        return ESP_ERR_WIFI_MODE;
    uint8_t enabled = requested != 0;
    if (nvs->auto_conn == enabled)
        return 0;
    nvs->auto_conn = enabled;
    int result = wifi_nvs_set(WIFI_NVS_ITEM_AUTO_CONN, enabled, g_ic.storage == 0);
    if (result != 0)
        return result;
    return wifi_nvs_commit();
}
