/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>
#include "net80211/ic.h"
#include "net80211/node.h"
#include "net80211/osi_funcs.h"
#include "net80211/vap.h"

extern void *g_wifi_global_lock;
/* Use a separate C name to preserve the external memcpy call. */
extern void *assoc_bssid_memcpy(void *, const void *, size_t) __asm__("memcpy");

int esp_wifi_get_assoc_bssid_internal(uint8_t *bssid)
{
    g_osi_funcs_p->_mutex_lock(g_wifi_global_lock);
    int result = -1;
    const struct net80211_vap *sta = net80211_sta_vap();
    if (sta != NULL && sta->state == NET80211_S_RUN) {
        const struct net80211_node *bss = sta->bss;
        if (bss != NULL) {
            assoc_bssid_memcpy(bssid, bss->macaddr, 6);
            result = 0;
        }
    }
    g_osi_funcs_p->_mutex_unlock(g_wifi_global_lock);
    return result;
}
