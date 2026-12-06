/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include "net80211/osi_funcs.h"
#include "pp/pm.h"

extern void wifi_log(int, int, int, const char *, ...);

void pm_coex_set_reconnect_policy(void)
{
    if (g_osi_funcs_p->_coex_status_get() != 0) {
        g_pm.reconnect_policy_clear = 0;
        wifi_log(6, 0x1000, 3, "Coexist: Wi-Fi connect fail, apply reconnect coex policy\n");
    }
}
