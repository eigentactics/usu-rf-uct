/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include "net80211/ic.h"

extern void **g_osi_funcs_p;
extern void *g_wifi_global_lock;

typedef void (*wifi_lock_fn)(void *);

void ieee80211_set_hmac_stop(uint8_t stop)
{
    ((wifi_lock_fn)g_osi_funcs_p[84 / 4])(g_wifi_global_lock);
    g_ic.hmac_stopped = stop;
    ((wifi_lock_fn)g_osi_funcs_p[88 / 4])(g_wifi_global_lock);
}
