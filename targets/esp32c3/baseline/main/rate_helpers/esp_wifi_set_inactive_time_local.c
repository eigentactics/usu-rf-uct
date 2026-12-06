/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include <string.h>
#include "net80211/config.h"
#include "net80211/ic.h"
#include "net80211/nvs.h"
#include "net80211/vap.h"

extern int wifi_nvs_set(uint32_t, uint32_t, uint8_t);

int esp_wifi_set_inactive_time_local(void *arg)
{
    const uint8_t *request = arg;
    uint32_t iface;
    const void *time_ptr;
    uint16_t seconds;

    memcpy(&iface,
           request + offsetof(struct wifi_inactive_time_args, interface),
           sizeof(iface));
    if (iface > 2u)
        return 258;

    memcpy(&time_ptr,
           request + offsetof(struct wifi_inactive_time_args, inactive_time),
           sizeof(time_ptr));
    memcpy(&seconds, time_ptr, sizeof(seconds));
    if ((iface == 0u && seconds <= 2u) ||
        (iface == 1u && seconds <= 9u))
        return 258;

    struct wifi_nvs *nvs = g_wifi_nvs;
    uint8_t mode = nvs->opmode;
    struct net80211_vap *iface_state;
    uint16_t *nvs_time;
    uint32_t key;

    if (iface == 0u) {
        if ((mode & 0xfdu) != 1u)
            return 258;
        memcpy(&iface_state, &g_ic.sta_vif, sizeof(iface_state));
        nvs_time = &nvs->sta_ina_time;
        key = WIFI_NVS_ITEM_STA_INA_TIME;
    } else {
        if (iface != 1u || (uint32_t)mode - 2u > 1u)
            return 258;
        memcpy(&iface_state, &g_ic.ap_vif, sizeof(iface_state));
        nvs_time = &nvs->ap_ina_time;
        key = WIFI_NVS_ITEM_AP_INA_TIME;
    }

    uint8_t persist = (g_ic.storage == 0u);
    memcpy(&iface_state->inactive_time, &seconds, sizeof(seconds));
    memcpy(nvs_time, &seconds, sizeof(seconds));
    return wifi_nvs_set(key, seconds, persist);
}
