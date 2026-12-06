/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>
#include "net80211/chm.h"
#include "net80211/frame.h"
#include "net80211/ic.h"
#include "net80211/node.h"
#include "net80211/nvs.h"
#include "net80211/osi_funcs.h"
#include "net80211/vap.h"
#include "net80211/wifi_defs.h"

extern uint8_t sta_csa_timer[20];

extern void wifi_log(unsigned, unsigned, unsigned, const char *, ...);
extern uint32_t chm_get_band_from_chan(uint8_t);
extern void cnx_csa_fn(void);
extern void wifi_mesh_event_post(uint32_t, void *, uint32_t);

int sta_rx_csa(struct net80211_node *ni, const uint8_t *csa)
{
    uint8_t requested = csa[offsetof(struct net80211_csa_ie, new_channel)];
    struct net80211_vap *sta = net80211_sta_vap();
    struct net80211_vap *ap = net80211_ap_vap();
    const uint8_t current = sta->chan[0];

    if ((uint8_t)(requested - CHM_CHANNEL_MIN) >
        CHM_CHANNEL_MAX - CHM_CHANNEL_MIN) {
        wifi_log(1, 0x8000, 2, "sta rx wrong csa channel=%d",
                 (unsigned)requested);
        return -1;
    }

    uint32_t current_band = chm_get_band_from_chan(current);
    if (current_band != chm_get_band_from_chan(
                            csa[offsetof(struct net80211_csa_ie, new_channel)]))
        return -1;

    uint32_t mesh = g_ic.mesh_enabled;
    if (mesh == 0 && g_ic.csa_in_progress == 1)
        return -1;

    requested = csa[offsetof(struct net80211_csa_ie, new_channel)];
    const char *source = ni != NULL ? "from beacon" : "from user";

    if (requested == current) {
        if (mesh != 0) {
            wifi_log(1, 0x8000, 3, "<%s>sta rx csa, unchanged, newchan=%d, old=%d, csa_count:%d",
                     source, (unsigned)requested, (unsigned)current,
                     (unsigned)csa[offsetof(struct net80211_csa_ie, count)]);
        }
        return -1;
    }

    if (mesh != 0 && ap != NULL) {
        uint8_t ap_channel = ap->chan[0];
        if (requested == ap_channel) {
            wifi_log(1, 0x8000, 3, "<%s>sta rx csa, unchanged, newchan=%d, old=%d, csa_count:%d",
                     source, (unsigned)requested, (unsigned)ap_channel,
                     (unsigned)csa[offsetof(struct net80211_csa_ie, count)]);
            return -1;
        }
    }

    wifi_log(1, 0x8000, 3, "sta rx csa, newchan=%d, old=%d",
             (unsigned)requested, (unsigned)current);

    g_ic.csa_in_progress = 1;
    uint8_t count = csa[offsetof(struct net80211_csa_ie, count)];
    struct wifi_nvs *nvs = g_wifi_nvs;
    g_ic.csa_count = count;
    requested = csa[offsetof(struct net80211_csa_ie, new_channel)];
    g_ic.csa_new_secondary = 0;
    g_ic.csa_new_chan = requested;

    uint8_t mode = nvs->opmode;
    if (mode == WIFI_MODE_APSTA && g_ic.active_node_count != 0) {
        uint8_t minimum = nvs->ap_csa_count;
        if (count < minimum)
            g_ic.csa_count = minimum;
    }

    uint8_t timer_count = g_ic.csa_count;
    if (mode == WIFI_MODE_APSTA)
        timer_count = (uint8_t)(timer_count + 1);

    g_osi_funcs_p->_timer_disarm(sta_csa_timer);
    g_osi_funcs_p->_timer_done(sta_csa_timer);
    g_osi_funcs_p->_timer_setfn(sta_csa_timer, (void *)cnx_csa_fn, NULL);

    uint32_t interval;
    if (g_ic.mesh_enabled != 0) {
        requested = csa[offsetof(struct net80211_csa_ie, new_channel)];
        uint8_t reference_channel = ap != NULL ? ap->chan[0] : current;
        wifi_log(1, 0x8000, 3, "<%s>sta rx csa, newchan=%d, old=%d, csa_count:%d",
                 source, (unsigned)requested, (unsigned)reference_channel,
                 (unsigned)csa[offsetof(struct net80211_csa_ie, count)]);

        uint8_t event_channel = g_ic.csa_new_chan;
        wifi_mesh_event_post(66, &event_channel, sizeof event_channel);
        interval = g_wifi_nvs->bcn_interval;
    } else {
        interval = sta->bss->intval;
    }

    g_osi_funcs_p->_timer_arm(sta_csa_timer, interval * timer_count, 0);

    wifi_log(1, 4, 4, "rx csa newchan=%d, old_chan=%d, start csa timer=%d",
             (unsigned)csa[offsetof(struct net80211_csa_ie, new_channel)],
             (unsigned)current,
             (unsigned)timer_count);
    return 0;
}
