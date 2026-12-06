/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include "net80211/ic.h"

extern int ieee80211_unregister_wapi_cb(void);

int ieee80211_register_wapi_cb(void *cb)
{
    (void)ieee80211_unregister_wapi_cb();
    g_ic.wapi_cb = cb;
    return 1;
}
