/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>
#include "net80211/cnx.h"
#include "net80211/ic.h"
#include "net80211/osi_funcs.h"
#include "net80211/vap.h"

extern uint8_t g_mesh_is_root;

extern void wifi_log(int, int, int, const char *, ...);
extern void cnx_connect_next_ap_timeout(void);

void cnx_connect_next_ap(void)
{
    if (g_ic.mesh_enabled != 0 && g_mesh_is_root == 0)
        return;

    if (g_cnxMgr.rc_count == 0)
        return;

    void *timer = g_cnxMgr.connect_next_ap_timer;
    g_osi_funcs_p->_timer_disarm(timer);
    g_osi_funcs_p->_timer_done(timer);
    g_osi_funcs_p->_timer_setfn(timer, (void *)cnx_connect_next_ap_timeout, NULL);
    g_osi_funcs_p->_timer_arm(timer, 0, 0);

    wifi_log(1, 4, 4, "connect status %d -> %d", (int)net80211_sta_vap()->connect_status, 1);
    net80211_sta_vap()->connect_status = 1;
}
