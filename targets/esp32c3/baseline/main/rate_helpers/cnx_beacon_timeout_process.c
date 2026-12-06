/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>
#include "net80211/ic.h"
#include "net80211/osi_funcs.h"
#include "net80211/vap.h"
#include "net80211/wifi_defs.h"

extern uint8_t g_mesh_is_root;
extern void wifi_log(int, int, int, const char *, ...);
extern void wifi_event_post(uint32_t, void *, uint32_t);
extern int pm_is_open(void);
extern void pm_disable_keep_alive_timer(void);
extern void mgd_probe_send_timeout(void);
extern void send_ap_probe(void);

/* Preserve the word-sized load and the explicit a0 argument in the object. */
extern uint32_t mesh_init_ps_word __asm__("g_mesh_init_ps_type");
extern void pm_stop_rv32(uint32_t) __asm__("pm_stop");

void cnx_beacon_timeout_process(void)
{
    struct net80211_vap *sta = net80211_sta_vap();

    if (sta->probe_recovery != 0) {
        wifi_log(1, 8, 4, "Beacon timeout process already ongoing");
        return;
    }

    wifi_log(1, 4, 3, "bcn_timeout,ap_probe_send_start");
    wifi_event_post(NET80211_WIFI_EVENT_STA_BEACON_TIMEOUT, NULL, 0);

    if (g_ic.mesh_enabled != 0 && g_mesh_is_root == 0 &&
        mesh_init_ps_word != 0 && pm_is_open() != 0) {
        pm_stop_rv32(0);
        pm_disable_keep_alive_timer();
    }

    net80211_sta_vap()->probe_recovery = 0;
    g_osi_funcs_p->_timer_done(net80211_sta_vap()->beacon_timer);
    g_osi_funcs_p->_timer_setfn(net80211_sta_vap()->beacon_timer,
                                (void *)mgd_probe_send_timeout, NULL);

    send_ap_probe();
}
