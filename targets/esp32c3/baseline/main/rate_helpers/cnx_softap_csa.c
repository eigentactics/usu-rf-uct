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
extern uint8_t cnx_csa_timer[20];

extern int chm_get_band_from_chan(uint8_t);
extern void wifi_log(int, int, int, const char *, ...);
extern void wifi_mesh_event_post(uint32_t, void *, uint32_t);
extern uint32_t ic_get_next_bcnoffset(void);
extern int cnx_csa_fn(void *);

int cnx_softap_csa(const uint8_t *channel, void *bss)
{
    struct net80211_vap *ap = net80211_ap_vap();
    if (ap == NULL)
        return -1;

    uint8_t mode = g_wifi_nvs->opmode;
    if ((uint8_t)(mode - 2) > 1 || g_ic.active_node_count == 0 || g_ic.csa_in_progress == 1)
        return -1;

    uint8_t target = channel[0];
    uint8_t current = ap->chan[0];
    if (current == target || current == 14 || target == 14)
        return -1;

    int current_band = chm_get_band_from_chan(current);
    if (current_band != chm_get_band_from_chan(channel[0]))
        return -1;

    wifi_log(1, 4, 3, "primary chan differ, old=%d, new=%d, start CSA timer",
             (int)ap->chan[0], (int)channel[0]);

    struct wifi_nvs *nvs = g_wifi_nvs;
    uint32_t mesh_enabled = g_ic.mesh_enabled;

    g_ic.csa_in_progress = 1;
    uint8_t count = nvs->ap_csa_count;
    g_ic.csa_count = count;
    if (mesh_enabled != 0) {
        if (count < 15)
            count = 15;
        g_ic.csa_count = count;
        wifi_log(1, 0x8000, 3, "<connect>csa, newchan=%d, old=%d, csa_count:%d",
                 (int)channel[0], (int)ap->chan[0], (int)count);
        uint8_t event_channel = channel[0];
        wifi_mesh_event_post(66, &event_channel, 1);
    }

    s_csa_timer_bss = bss;
    g_ic.csa_new_chan = channel[0];
    g_ic.csa_new_secondary = channel[1];

    nvs = g_wifi_nvs;
    count = g_ic.csa_count;
    if (nvs->opmode == 3)
        count = (uint8_t)(count + 1);

    g_osi_funcs_p->_timer_disarm(cnx_csa_timer);
    g_osi_funcs_p->_timer_done(cnx_csa_timer);
    g_osi_funcs_p->_timer_setfn(cnx_csa_timer, (void *)cnx_csa_fn, 0);

    void (*arm)(void *, uint32_t, bool) = g_osi_funcs_p->_timer_arm;
    uint16_t beacon_interval = g_wifi_nvs->bcn_interval;
    uint32_t offset = ic_get_next_bcnoffset();
    arm(cnx_csa_timer, (uint32_t)beacon_interval * count + offset, 0);

    offset = ic_get_next_bcnoffset();
    wifi_log(1, 4, 4, "softap switch channel, csa_count:%d, bcnoffset:%lu",
             (int)count, (unsigned int)offset);
    return 0;
}
