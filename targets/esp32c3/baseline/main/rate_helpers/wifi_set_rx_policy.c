/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include "net80211/cnx.h"
#include "net80211/ic.h"
#include "net80211/node.h"
#include "net80211/offchan.h"
#include "net80211/vap.h"

extern void ic_set_mac(uint32_t, uint8_t *);
extern void ic_set_bssid(uint32_t, uint8_t *);
extern void ic_set_rx_policy(uint32_t, uint32_t, uint32_t, uint32_t);
extern void ic_set_rx_policy_ubssid_check(uint32_t, uint32_t);

/*
 * The connection manager is reached through g_ic's first word (reserved_000;
 * g_cnxMgr elsewhere).
 */

/*
 * Every field is read through a volatile access, as in the original.
 * Policies 0-9 configure the STA (interface 0) and SoftAP (interface 1)
 * address filters; 13 is the off-channel (ROC) policy.
 */
int wifi_set_rx_policy(uint32_t policy)
{
    volatile uint8_t *const current_policy = &g_ic.rx_policy;
    volatile struct offchan_ctx *const offchan = &g_offchan_ctx;
    const struct net80211_vap *const sta = *(struct net80211_vap *const volatile *)&g_ic.sta_vif;

    switch (policy) {
    case 0:
        ic_set_mac(0, g_ic.sta_mac);
        ic_set_mac(1, g_ic.ap_mac);
        ic_set_rx_policy(0, 0, 0, 0);
        ic_set_rx_policy(1, 0, 0, 0);
        ic_set_rx_policy_ubssid_check(0, 0);
        break;

    case 1:
        ic_set_mac(0, g_ic.sta_mac);
        goto set_local_bssid;

    case 2:
        ic_set_rx_policy(0, 0, 0, 0);
        ic_set_rx_policy_ubssid_check(0, 0);
        break;

    case 3:
        ic_set_rx_policy(0, 2, 1, 1);
        ic_set_rx_policy_ubssid_check(0, 0);
        break;

    case 4:
        if (*(const volatile uint32_t *)&sta->state == NET80211_S_RUN)
            goto set_peer_bssid;
        goto set_station_policy;

    case 5:
    set_station_policy:
        ic_set_rx_policy(0, 0, 1, 1);
        ic_set_rx_policy_ubssid_check(0, 0);
        break;

    case 6:
    set_peer_bssid: {
        const uint8_t *const cnx_mgr = *(uint8_t *const volatile *)(const void *)&g_ic;
        struct net80211_node *const bss =
            *(struct net80211_node *const volatile *)(const void *)(
                cnx_mgr + NET80211_CNX_OFFSET(current_bss));

        ic_set_bssid(0, bss->macaddr);
        ic_set_rx_policy(0, *(const volatile uint32_t *)&g_ic.mesh_enabled != 0 ? 2u : 1u, 1, 1);
        ic_set_rx_policy_ubssid_check(0, 1);
        break;
    }

    case 7:
    set_local_bssid:
        ic_set_bssid(0, g_ic.sta_mac);
        goto set_station_policy;

    case 8:
        ic_set_mac(1, g_ic.ap_mac);
        ic_set_bssid(1, g_ic.ap_mac);
        ic_set_rx_policy(1, 0, 1, 1);
        break;

    case 9:
        ic_set_rx_policy(1, 0, 0, 0);
        break;

    case 13:
        offchan->saved_rx_policy = *current_policy;
        if (offchan->allow_broadcast != 0) {
            /* The original reads the interface as its low byte. */
            const volatile uint8_t *ifx = (const volatile uint8_t *)&offchan->ifx;
            ic_set_rx_policy(*ifx, 2, 2, 1);
            ic_set_rx_policy_ubssid_check(*ifx, 0);
        }
        break;

    default:
        return 0;
    }

    *current_policy = (uint8_t)policy;
    return 1;
}
