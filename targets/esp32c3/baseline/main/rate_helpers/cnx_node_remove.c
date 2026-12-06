/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>
#include "net80211/ht.h"
#include "net80211/ic.h"
#include "net80211/node.h"
#include "net80211/nvs.h"
#include "net80211/osi_funcs.h"
#include "net80211/vap.h"
#include "net80211/wpa_funcs.h"

extern void *g_wifi_global_lock;

extern void ic_del_key(uint8_t);
extern void ieee80211_pwrsave_node_cleanup(struct net80211_node *);
extern void ieee80211_ht_node_cleanup(void *);
extern int chm_get_current_band(void);
extern void ieee80211_set_phy_bw(uint32_t, uint32_t, uint32_t);
extern void ieee80211_update_channel(void *);
extern int hostap_ht_operation_update(void *);

typedef uint16_t alias_u16 __attribute__((__may_alias__));
typedef uint32_t alias_u32 __attribute__((__may_alias__));

void cnx_node_remove(struct net80211_node *node)
{
    struct net80211_vap *ap = net80211_ap_vap();
    uint8_t *ap_bytes = (uint8_t *)ap;     /* fields not yet named in vap.h */
    uint8_t *node_bytes = (uint8_t *)node; /* likewise for node.h */
    uint8_t limit = g_wifi_nvs->ap_max_conn;

    for (uint8_t slot = 1; slot <= limit; ++slot) {
        struct net80211_node **entry = net80211_ap_node_slot(ap, slot);

        if (*entry != node)
            continue;

        const struct wpa_funcs *wpa = g_ic.wpa_cb;
        if (wpa != NULL)
            wpa->wpa_ap_remove(node->macaddr);

        ic_del_key(node->key_index);
        g_osi_funcs_p->_free(g_ic.keys[node->key_index]);
        g_ic.keys[node->key_index] = NULL;

        ieee80211_pwrsave_node_cleanup(node);

        if ((*(const alias_u16 *)(node_bytes +
                                  offsetof(struct net80211_node, htcap)) &
             IEEE80211_HTCAP_40INTOLERANT) != 0)
            --ap_bytes[offsetof(struct net80211_vap,
                                ht40_intolerant_count)];

        if ((node->flags & NET80211_NODE_F_HT) != 0) {
            ieee80211_ht_node_cleanup(node);
        } else if (node_bytes[offsetof(struct net80211_node,
                                      nonht_counted)] != 0) {
            node_bytes[offsetof(struct net80211_node, nonht_counted)] = 0;
            if (ap_bytes[offsetof(struct net80211_vap,
                                  nonht_sta_count)] != 0)
                --ap_bytes[offsetof(struct net80211_vap,
                                    nonht_sta_count)];
        }

        if ((*(const alias_u32 *)(ap_bytes +
                                  offsetof(struct net80211_vap,
                                           nonht_sta_count)) &
             0x00ff00ffu) == 0 &&
            (*(const alias_u32 *)(ap_bytes +
                                  offsetof(struct net80211_vap, flags_ht)) &
             IEEE80211_FHT_USEHT40) != 0) {
            uint32_t band = (uint32_t)chm_get_current_band();
            ieee80211_set_phy_bw(1, 2, band);
            ieee80211_update_channel(ap->chan);
        }

        if (hostap_ht_operation_update(ap) > 0)
            g_ic.beacon_update_pending = 1;

        g_osi_funcs_p->_free(node);
        g_osi_funcs_p->_mutex_lock(g_wifi_global_lock);
        *entry = NULL;
        ap->node_bitmap &= ~(UINT32_C(1) << (slot & 31u));
        g_osi_funcs_p->_mutex_unlock(g_wifi_global_lock);
        return;
    }
}
