/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>
#include "net80211/ic.h"
#include "net80211/osi_funcs.h"
#include "net80211/vap.h"

extern uint8_t gScanStruct[];

extern void cnx_beacon_timeout(void);
extern void mgd_probe_send_timeout(void);
extern void send_ap_probe(void);
extern void pm_send_probe_stop(void);
extern void wifi_log(int, int, int, const char *, ...);
extern void ieee80211_sta_new_state(struct ieee80211com *, int, int);

/* Beacon-timeout recovery: up to four AP probes, then disassociate. */
void mgd_probe_send_timeout_process(void)
{
    uint8_t count = net80211_sta_vap()->probe_recovery;

    if (count == 0)
        g_osi_funcs_p->_timer_disarm(net80211_sta_vap()->beacon_timer);

    g_osi_funcs_p->_timer_done(net80211_sta_vap()->beacon_timer);

    if (count != 0 && count <= 4) {
        g_osi_funcs_p->_timer_setfn(net80211_sta_vap()->beacon_timer,
                                    (void *)mgd_probe_send_timeout, 0);
        send_ap_probe();
        return;
    }

    g_osi_funcs_p->_timer_setfn(net80211_sta_vap()->beacon_timer,
                                (void *)cnx_beacon_timeout, 0);

    if (count == 0) {
        struct net80211_vap *sta = net80211_sta_vap();
        g_osi_funcs_p->_timer_arm(sta->beacon_timer,
                                  ((uint32_t)sta->inactive_time * 1000u) >> 1, 0);
        return;
    }

    pm_send_probe_stop();
    wifi_log(1, 4, 3, "ap_probe_send over, reset wifi status to disassoc");
    ieee80211_sta_new_state(&g_ic, NET80211_S_INIT, 0xc800);

    int scanning = gScanStruct[70] & 1;
    int old_state = net80211_sta_vap()->connect_status;
    int new_state = scanning ? 3 : 0;
    if (scanning)
        wifi_log(1, 4, 4, "connect status %d -> %d", old_state, new_state);
    else
        wifi_log(1, 4, 4, "connect status %d -> %d", old_state, new_state);

    net80211_sta_vap()->connect_status = (uint8_t)new_state;
}
