/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

#include "net80211/osi_funcs.h"
#include "net80211/scan.h"

extern void *g_wifi_global_lock;
extern void wifi_log(unsigned, unsigned, unsigned, const char *, ...);

uint8_t scan_get_scan_id(void)
{
    g_osi_funcs_p->_mutex_lock(g_wifi_global_lock);
    /* Retail reads only the low byte of the little-endian scan_id. */
    uint8_t id = *(const volatile uint8_t *)&g_scan->scan_id;
    g_osi_funcs_p->_mutex_unlock(g_wifi_global_lock);

    wifi_log(1u, 8u, 5u, "get_scan_id=%d",
             (int)((volatile struct net80211_scan *)g_scan)->scan_id);
    return id;
}
