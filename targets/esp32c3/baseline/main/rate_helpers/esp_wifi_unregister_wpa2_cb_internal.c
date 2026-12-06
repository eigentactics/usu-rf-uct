/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include "net80211/ic.h"
#include "net80211/osi_funcs.h"

int esp_wifi_unregister_wpa2_cb_internal(void)
{
    if (g_ic.wpa2_cb != NULL)
        g_osi_funcs_p->_free(g_ic.wpa2_cb);
    g_ic.wpa2_cb = NULL;
    return 0;
}
