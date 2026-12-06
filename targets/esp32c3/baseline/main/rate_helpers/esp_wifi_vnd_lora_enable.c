/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include <stddef.h>
#include <string.h>
#include "net80211/ic.h"
#include "net80211/nvs.h"
#include "net80211/osi_funcs.h"

extern void *g_wifi_global_lock;
extern void ieee80211_add_ie_vendor_esp_head(void *, uint8_t, uint8_t, uint8_t);

int esp_wifi_vnd_lora_enable(uint32_t selector)
{
    const uint8_t enabled =
        ((selector == 0 ? g_wifi_nvs->sta_phym : g_wifi_nvs->ap_phym) == 4);
    uint8_t *ie;

    ie = g_ic.vnd_lora_ie[0];
    if (ie != NULL && selector == 0) {
        ie[9] = enabled;
        return 0;
    }

    ie = g_ic.vnd_lora_ie[1];
    if (ie != NULL && selector == 1) {
        ie[9] = enabled;
        return 0;
    }

    ie = g_osi_funcs_p->_wifi_malloc(13);
    if (ie == NULL)
        return 257;

    ieee80211_add_ie_vendor_esp_head(ie + 2, 7, 1, 9);
    ie[10] = 2;
    ie[11] = 32;
    ie[12] = 33;
    ie[9] = enabled;

    g_osi_funcs_p->_mutex_lock(g_wifi_global_lock);

    const uint16_t length = 11;
    if (selector == 0) {
        g_ic.vnd_lora_ie[0] = ie;
        memcpy(ie, &length, sizeof length);
    } else if (selector == 1) {
        g_ic.vnd_lora_ie[1] = ie;
        memcpy(ie, &length, sizeof length);
        g_ic.beacon_update_pending = 1;
    }

    g_osi_funcs_p->_mutex_unlock(g_wifi_global_lock);
    return 0;
}
