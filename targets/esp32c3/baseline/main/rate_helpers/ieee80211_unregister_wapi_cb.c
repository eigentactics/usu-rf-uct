/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include "net80211/ic.h"
#include "net80211/osi_funcs.h"

int ieee80211_unregister_wapi_cb(void)
{
    if (g_ic.wapi_cb != NULL)
        g_osi_funcs_p->_free(g_ic.wapi_cb);
    g_ic.wapi_cb = NULL;
    return 0;
}
