/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include "net80211/cnx.h"
#include "net80211/ic.h"
#include "net80211/osi_funcs.h"
#include "net80211/vap.h"
#include "net80211/wifi_defs.h"
#include "core/wifi_menuconfig.h"

extern void wifi_check_and_handle_rmac_timer_pending(void);
extern int pm_wake_up(void);
extern int pm_wake_done(void);
extern int offchan_in_progress(void);
extern void chm_cancel_op(uint8_t);
extern int scan_cancel(void);
extern void cnx_csa_cancel_pending_connect(void);
extern void ieee80211_sta_new_state(void *, int, int);
extern void cnx_remove_all_rc(void);

/*
 * The original passes wifi_log's a0 straight on as chm_cancel_op's
 * argument without reloading it; these aliases reproduce that.
 */
extern uintptr_t wifi_log_a0(int, int, int, const char *, ...) __asm__("wifi_log");
extern void chm_cancel_op_a0(uintptr_t) __asm__("chm_cancel_op");

int ieee80211_sta_disconnect(void)
{
    if (net80211_sta_vap() == 0)
        return ESP_ERR_WIFI_CONN;

    if (g_wifi_menuconfig.privacy_enhancements != 0 && g_ic.mesh_enabled == 0)
        wifi_check_and_handle_rmac_timer_pending();

    pm_wake_up();
    if (offchan_in_progress() != 0)
        chm_cancel_op_a0(wifi_log_a0(1, 2, 4, "Disconnect: Cancelling offchan op before sending deauth"));

    scan_cancel();
    cnx_csa_cancel_pending_connect();

    struct net80211_vap *sta = net80211_sta_vap();
    if (sta->state != NET80211_S_INIT) {
        ieee80211_sta_new_state(&g_ic, 0, 0);
        pm_wake_done();
        return 0;
    }

    g_osi_funcs_p->_timer_disarm(sta->mlme_timer);
    g_osi_funcs_p->_timer_done(net80211_sta_vap()->mlme_timer);
    g_osi_funcs_p->_timer_disarm(net80211_sta_vap()->beacon_timer);
    g_osi_funcs_p->_timer_done(net80211_sta_vap()->beacon_timer);
    g_osi_funcs_p->_timer_disarm(
        NET80211_CNX_BYTES + NET80211_CNX_OFFSET(connect_next_ap_timer));
    g_osi_funcs_p->_timer_done(
        NET80211_CNX_BYTES + NET80211_CNX_OFFSET(connect_next_ap_timer));

    cnx_remove_all_rc();
    pm_wake_done();
    return g_ic.mesh_enabled != 0 ? -1 : 0;
}
