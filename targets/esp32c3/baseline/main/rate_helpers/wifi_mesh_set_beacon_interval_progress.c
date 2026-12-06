/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <string.h>
#include "net80211/ic.h"
#include "net80211/nvs.h"
#include "net80211/wifi_defs.h"

extern struct wifi_nvs *wifi_nvs_get(void);
extern int wifi_nvs_set(uint32_t, uint32_t, uint8_t);
extern int wifi_nvs_commit(void);
extern void ic_set_beacon_int(uint32_t);

int wifi_mesh_set_beacon_interval_progress(void *arg)
{
    if (arg == NULL)
        return ESP_ERR_INVALID_ARG;
    struct wifi_nvs *nvs = wifi_nvs_get();
    if (nvs == NULL)
        return ESP_ERR_INVALID_ARG;
    uint32_t interval;
    memcpy(&interval, (const uint8_t *)arg + 12, sizeof interval);
    if (interval < 100u || interval > 60000u)
        interval = 100u;
    uint8_t to_flash = (uint8_t)(g_ic.storage == 0);
    uint16_t stored_interval = (uint16_t)interval;
    memcpy(&nvs->bcn_interval, &stored_interval, sizeof stored_interval);
    (void)wifi_nvs_set(30u, interval, to_flash); /* item 30: "bcn.interval" */
    (void)wifi_nvs_commit();
    ic_set_beacon_int((interval / 100u) * 102400u);
    g_ic.beacon_update_pending = 1;
    return 0;
}
