/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include <stddef.h>
#include "net80211/ic.h"
#include "net80211/osi_funcs.h"

extern void *g_wifi_global_lock;

int esp_wifi_vnd_lora_disable(uint32_t mode)
{
    g_osi_funcs_p->_mutex_lock(g_wifi_global_lock);

    void *entry = g_ic.vnd_lora_ie[0];
    if (entry != NULL && mode == 0) {
        g_osi_funcs_p->_free(entry);
        g_ic.vnd_lora_ie[0] = NULL;
    } else {
        entry = g_ic.vnd_lora_ie[1];
        if (entry != NULL && mode == 1) {
            g_osi_funcs_p->_free(entry);
            g_ic.vnd_lora_ie[1] = NULL;
            g_ic.beacon_update_pending = (uint8_t)mode;
        }
    }

    g_osi_funcs_p->_mutex_unlock(g_wifi_global_lock);
    return 0;
}
