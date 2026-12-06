/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include "net80211/ic.h"
#include "net80211/osi_funcs.h"
#include "net80211/vap.h"

extern void *g_wifi_global_lock;

/*
 * 86 while the interface runs (or is absent), otherwise 90 plus its
 * enum net80211_state.
 */
int get_wifi_internal_state(int ifx)
{
    uint32_t result = 86;

    g_osi_funcs_p->_mutex_lock(g_wifi_global_lock);

    if (ifx == 0 || ifx == 1) {
        const struct net80211_vap *vap =
            (const struct net80211_vap *)(ifx == 0 ? g_ic.sta_vif : g_ic.ap_vif);

        if (vap != NULL) {
            uint32_t state = vap->state;
            if (state != NET80211_S_RUN)
                result = state + UINT32_C(90);
        }
    }

    g_osi_funcs_p->_mutex_unlock(g_wifi_global_lock);

    return (int)result;
}
