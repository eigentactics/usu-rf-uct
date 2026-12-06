/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

#include "net80211/osi_funcs.h"
#include "net80211/scan.h"

extern void *g_wifi_global_lock;
extern void wifi_log(unsigned, unsigned, unsigned, const char *, ...);

void scan_set_scan_id(uint32_t scan_id)
{
    g_osi_funcs_p->_mutex_lock(g_wifi_global_lock);
    ((volatile struct net80211_scan *)g_scan)->scan_id = scan_id;
    g_osi_funcs_p->_mutex_unlock(g_wifi_global_lock);

    wifi_log(1u, 8u, 5u, "set_scan_id=%d",
             (int)((volatile struct net80211_scan *)g_scan)->scan_id);
}
