/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include "net80211/ic.h"
#include "net80211/wifi_defs.h"

extern int wifi_init_completed(void);

int esp_wifi_register_80211_tx_cb(void *cb)
{
    if (!wifi_init_completed())
        return ESP_ERR_WIFI_NOT_INIT;
    g_ic.raw_80211_tx_cb = cb;
    return 0;
}
