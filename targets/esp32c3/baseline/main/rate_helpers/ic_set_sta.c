/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>
#include <string.h>
#include "net80211/ic.h"
#include "net80211/node.h"
#include "net80211/vap.h"
#include "pp/if_hwctrl.h"

extern void **g_osi_funcs_p;
extern void *g_wifi_global_lock;
extern uint8_t ieee80211_phy_type_get(void *);
extern void ic_set_trc(void *);

void ic_set_sta(uint8_t operation, uint8_t *sta_bytes)
{
    struct net80211_node *sta = (struct net80211_node *)sta_bytes;
    struct net80211_vap *owner;
    uint16_t id;
    uint32_t owner_state;
    struct ic_trc_params params;
    typedef void (*lock_fn)(void *);

    if (sta == NULL)
        return;

    memcpy(&owner, &sta->vap, sizeof owner);
    if (owner == NULL)
        return;

    memcpy(&id, &sta->associd, sizeof id);
    id &= UINT16_C(0x0fff);
    memcpy(&owner_state, &owner->iface, sizeof owner_state);
    uint8_t enabled = owner_state != 0;

    uint8_t phy_type = ieee80211_phy_type_get(sta);
    memset(&params, 0, sizeof params);
    params.enable = operation;
    params.ifx = enabled;
    params.addr = sta->macaddr;
    params.index = enabled ? (uint8_t)id : 0;
    params.aid = id;
    params.phy_type = phy_type;
    params.rssi = *(uint8_t *)&sta->rssi < 128
        ? (int32_t)*(uint8_t *)&sta->rssi
        : (int32_t)*(uint8_t *)&sta->rssi - 256;
    params.lr_rates = &sta->lr_rates_id;
    params.max_rate = sta->max_rate;
    params.sig = sta->sig;
    params.htparam = sta->htparam;
    ic_set_trc(&params);

    if (!enabled)
        return;

    ((lock_fn)g_osi_funcs_p[21])(g_wifi_global_lock);
    uint8_t count = g_ic.active_node_count;
    if (operation != 0)
        g_ic.active_node_count = (uint8_t)(count + 1);
    else if (count != 0)
        g_ic.active_node_count = (uint8_t)(count - 1);
    ((lock_fn)g_osi_funcs_p[22])(g_wifi_global_lock);
}
