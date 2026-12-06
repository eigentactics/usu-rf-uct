/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include <string.h>
#include "net80211/chm.h"
#include "net80211/cnx.h"
#include "net80211/vap.h"

extern uint8_t g_mesh_is_root;
extern uint8_t g_mesh_self_organized;

extern struct chm_chan *chm_get_current_channel(void);
extern void wifi_log(int, int, int, const char *, ...);
extern void pm_wake_done(void);
extern void wifi_set_rx_policy(uint32_t);
extern int cnx_softap_csa(const struct chm_chan *, void *);
extern void ieee80211_update_channel(void *);
extern int chm_acquire_lock(uint32_t, void *, void *);
extern void chm_start_op(const void *, uint32_t, uint32_t, void *, uint32_t,
                         void *);
extern void cnx_connect_op(void *, int);

static uint8_t *load_ptr(const uint8_t *p)
{
    uint8_t *value;
    memcpy(&value, p, sizeof value);
    return value;
}

static uint32_t load_u32(const uint8_t *p)
{
    uint32_t value;
    memcpy(&value, p, sizeof value);
    return value;
}

static void store_u32(uint8_t *p, uint32_t value)
{
    memcpy(p, &value, sizeof value);
}

int cnx_connect_to_bss(struct net80211_node *bss)
{
    struct net80211_node *connected_bss = (struct net80211_node *)load_ptr(
        NET80211_CNX_BYTES + NET80211_CNX_OFFSET(current_bss));
    struct net80211_vap *ap = (struct net80211_vap *)load_ptr(
        NET80211_IC_BYTES + NET80211_IC_OFFSET(ap_vif));
    struct net80211_vap *sta = (struct net80211_vap *)load_ptr(
        NET80211_IC_BYTES + NET80211_IC_OFFSET(sta_vif));
    struct chm_chan *current_channel = chm_get_current_channel();

    if (load_u32(NET80211_IC_BYTES + NET80211_IC_OFFSET(mesh_enabled)) != 0 &&
        g_mesh_is_root == 0 && g_mesh_self_organized != 0)
        connected_bss = 0;

    int primary = bss ? bss->chan[0] : 255;
    int secondary = bss ? bss->chan[1] : 255;
    wifi_log(1, 4, 4, "new_bss=%p, cur_bss=%p, new_chan=<%d,%d>, cur_chan=%d",
             (void *)bss, (void *)connected_bss, primary, secondary,
             (int)current_channel->primary);

    if (!bss)
        return 1;

    if (connected_bss == bss &&
        connected_bss->chan[0] == current_channel->primary) {
        uint8_t *state = load_ptr(NET80211_IC_BYTES +
                                  NET80211_IC_OFFSET(sta_vif));
        store_u32(NET80211_CNX_BYTES + NET80211_CNX_OFFSET(handoff_flags),
                  load_u32(NET80211_CNX_BYTES +
                           NET80211_CNX_OFFSET(handoff_flags)) |
                      NET80211_CNX_HANDOFF_COMPLETE);
        wifi_log(1, 4, 4, "connect status %d -> %d",
                 (int)state[offsetof(struct net80211_vap, connect_status)],
                 NET80211_CONNECT_STATUS_CONNECTED);
        load_ptr(NET80211_IC_BYTES + NET80211_IC_OFFSET(sta_vif))
            [offsetof(struct net80211_vap, connect_status)] =
                NET80211_CONNECT_STATUS_CONNECTED;
        pm_wake_done();
        return 0;
    }

    wifi_log(1, 12, 4, "filter: set rx policy=%d", 5);
    wifi_set_rx_policy(5);

    struct chm_chan *requested_channel = (struct chm_chan *)bss->chan;
    if (cnx_softap_csa(requested_channel, bss) == 0)
        return 0;

    bss->key_index = 4;
    uint8_t requested_secondary = bss->chan[1];
    struct net80211_vap *owner = bss->vap;
    const uint16_t zero = 0;
    memcpy(&bss->associd, &zero, sizeof zero);
    owner->chan[1] = requested_secondary;
    owner->chan[0] = bss->chan[0];

    if (!sta || owner != sta) {
        wifi_log(1, 2048, 1, "%s %d\n", "wl_cnx.c", 1193);
        for (;;)
            ;
    }

    struct chm_chan *update_channel = requested_channel;
    if (ap) {
        uint8_t ap_primary = ap->chan[0];
        uint8_t requested_primary = bss->chan[0];
        if (requested_primary == ap_primary && requested_secondary == 0) {
            uint8_t ap_secondary = ap->chan[1];
            if ((ap_secondary == 1 &&
                 (uint8_t)(requested_primary - 1) <= 8) ||
                (ap_secondary == 2 &&
                 (uint8_t)(requested_primary - 5) <= 8)) {
                wifi_log(1, 4, 4, "sta/ap in the same channel, but ap is ht40, use ht40");
                update_channel = (struct chm_chan *)ap->chan;
            }
        }
    }

    ieee80211_update_channel(update_channel);
    uint32_t mac_timer = *(volatile uint32_t *)(uintptr_t)0x60035000u;
    store_u32(NET80211_CNX_BYTES + NET80211_CNX_OFFSET(connect_started_at),
              mac_timer);

    void *connect_callback = (void *)cnx_connect_op;
    if (chm_acquire_lock(3, connect_callback, bss) != 0) {
        wifi_log(1, 4, 4, "fail to get chan lock");
        return 1;
    }

    if (bss->chan[0] != current_channel->primary)
        chm_start_op(requested_channel, 0, 0, connect_callback, 0, bss);
    else
        cnx_connect_op(bss, 0);

    return 2;
}
