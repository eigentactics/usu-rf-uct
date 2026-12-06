/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include "net80211/ic.h"
#include "net80211/osi_funcs.h"

extern void *g_wifi_global_lock;

int esp_wifi_disarm_sta_connection_timer_internal(void)
{
    g_osi_funcs_p->_mutex_lock(g_wifi_global_lock);
    uint8_t *sta = g_ic.sta_vif;
    if (sta != NULL) {
        void *timer = sta + 4;
        g_osi_funcs_p->_timer_disarm(timer);
        g_osi_funcs_p->_timer_done(timer);
    }
    g_osi_funcs_p->_mutex_unlock(g_wifi_global_lock);
    return 0;
}
