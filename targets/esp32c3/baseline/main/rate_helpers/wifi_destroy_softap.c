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
extern void ftm_responder_cleanup(void);
extern void ic_register_rx_cb(void *, int);
extern void ic_set_interface(int, uint8_t *);
extern void ieee80211_free_beacon_eb(void);

void wifi_destroy_softap(void)
{
    struct net80211_vap *ap = net80211_ap_vap();

    if (ap != NULL) {
        if (ap->phymode == 3)
            ieee80211_ht_deattach(ap);

        ftm_responder_cleanup();
        g_osi_funcs_p->_mutex_lock(g_wifi_global_lock);

        const struct wifi_osi_funcs *osi = g_osi_funcs_p;
        void *lock = g_wifi_global_lock;
        g_ic.ap_vif = NULL;
        osi->_mutex_unlock(lock);

        g_osi_funcs_p->_free(ap->nodes[0]);
        g_osi_funcs_p->_free(ap);
        ic_register_rx_cb(NULL, 1);
    }

    ic_set_interface(1, g_ic.ap_vif);
    ieee80211_free_beacon_eb();
}
