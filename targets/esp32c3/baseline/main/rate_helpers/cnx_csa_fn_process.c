/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>
#include "net80211/ic.h"
#include "net80211/node.h"
#include "net80211/nvs.h"
#include "net80211/osi_funcs.h"
#include "net80211/vap.h"

extern void *s_csa_timer_bss;
extern void wifi_log(int, int, int, const char *, ...);
extern void ieee80211_update_channel(void *);
extern int cnx_connect_to_bss(void *);
extern void wifi_station_save_ap_channel(uint8_t);
extern struct wifi_nvs *wifi_nvs_get(void);
extern int wifi_nvs_set(uint32_t, uint32_t, uint32_t);
extern void ieee80211_adjust_2nd_chan(void);
extern int wifi_nvs_commit(void);

int cnx_csa_fn_process(void)
{
    struct net80211_vap *sta = net80211_sta_vap();
    uint8_t initial_channel = g_ic.csa_new_chan;
    struct net80211_vap *ap = net80211_ap_vap();

    wifi_log(1, 4, 3, "switch to channel %d", (unsigned)initial_channel);

    if (sta != NULL) {
        struct net80211_node *bss = sta->bss;
        if (bss != NULL) {
            uint8_t secondary = g_ic.csa_new_secondary;
            bss->chan[1] = secondary;
            sta->chan[1] = secondary;
            uint8_t primary = g_ic.csa_new_chan;
            bss->chan[0] = primary;
            sta->chan[0] = primary;
            wifi_log(1, 0xc000, 4, "sta switch to chan=%d width=%d",
                     (unsigned)primary, (unsigned)secondary);
        }
    }

    if (ap != NULL && (ap->started & NET80211_VAP_AP_STARTED) != 0) {
        wifi_log(1, 0xc000, 4, "ap switch to chan=%d width=%d",
                 (unsigned)ap->chan[0], (unsigned)ap->chan[1]);
    }

    /* csa_new_chan and csa_new_secondary form the channel pair. */
    ieee80211_update_channel(&g_ic.csa_new_chan);

    void *bss = s_csa_timer_bss;
    if (bss != NULL) {
        if (cnx_connect_to_bss(bss) == 1)
            wifi_log(1, 0x8004, 2, "csa: deferred connect dropped, channel is reserved");
        s_csa_timer_bss = NULL;
    }

    uint32_t mesh_enabled = g_ic.mesh_enabled;
    g_ic.csa_in_progress = 0;
    if (mesh_enabled == 0)
        return 0;

    wifi_station_save_ap_channel(g_ic.csa_new_chan);
    if (g_wifi_nvs->opmode != 3)
        return 0;

    struct wifi_nvs *nvs = wifi_nvs_get();
    uint8_t channel = g_ic.csa_new_chan;
    uint8_t storage = g_ic.storage;
    nvs->ap_chan = channel;
    int result = wifi_nvs_set(26, channel, storage == 0);
    if (result != 0)
        return result;

    ieee80211_adjust_2nd_chan();
    g_ic.beacon_update_pending = 1;
    return wifi_nvs_commit();
}
