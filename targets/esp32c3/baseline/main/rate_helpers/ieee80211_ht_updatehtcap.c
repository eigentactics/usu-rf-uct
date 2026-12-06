/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include "net80211/ht.h"

extern uint32_t chm_get_current_band(void);
extern void ieee80211_parse_htcap(struct net80211_node *, const uint8_t *);
extern void ieee80211_set_phy_bw(uint32_t, uint32_t, uint32_t);
extern void ieee80211_update_channel(uint8_t *);
extern void wifi_log(unsigned, unsigned, unsigned, const char *, ...);

void ieee80211_ht_updatehtcap(struct net80211_node *ni, const uint8_t *ie)
{
    struct net80211_vap *vap = ni->vap;

    uint32_t band = chm_get_current_band();
    ieee80211_parse_htcap(ni, ie);

    if (vap->flags_ht & IEEE80211_FHT_USEHT40) {
        uint16_t htcap = ni->htcap;

        if (htcap & IEEE80211_HTCAP_40INTOLERANT) {
            ni->chan[1] = 0;
            vap->ht40_intolerant_count =
                (uint8_t)(vap->ht40_intolerant_count + 1u);
            wifi_log(1u, 4u, 4u, "ht40 intolerant sta bss->bss_channel prim %d second %d \n",
                     (unsigned)ni->chan[0], 0u);
            ieee80211_set_phy_bw(1u, 1u, band);
        } else if (htcap & IEEE80211_HTCAP_CHWIDTH40) {
            ni->chan[1] = vap->chan[1];
        }
    }

    ieee80211_update_channel(ni->chan);
}
