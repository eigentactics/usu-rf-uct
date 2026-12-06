/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>
#include "net80211/ic.h"
#include "net80211/osi_funcs.h"
#include "net80211/vap.h"

extern void *g_wifi_global_lock;

extern void ieee80211_ht_deattach(struct net80211_vap *);
extern void cnx_clear_blacklist(void);
extern void cnx_remove_all_rc(void);
extern void ic_register_rx_cb(void *, int);
extern void ic_set_interface(int, uint8_t *);

void wifi_destroy_sta(void)
{
    struct net80211_vap *sta = net80211_sta_vap();

    if (sta != NULL) {
        if (sta->phymode == 3)
            ieee80211_ht_deattach(sta);

        g_osi_funcs_p->_mutex_lock(g_wifi_global_lock);

        const struct wifi_osi_funcs *osi = g_osi_funcs_p;
        void *lock = g_wifi_global_lock;
        g_ic.sta_vif = NULL;
        osi->_mutex_unlock(lock);

        g_osi_funcs_p->_free(sta->bcast_node);
        g_osi_funcs_p->_free(sta);

        cnx_clear_blacklist();
        cnx_remove_all_rc();
        ic_register_rx_cb(NULL, 0);
    }

    ic_set_interface(0, g_ic.sta_vif);
}
