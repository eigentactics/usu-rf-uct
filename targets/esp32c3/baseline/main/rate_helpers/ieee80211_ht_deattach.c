/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include "net80211/ht.h"
#include "net80211/ic.h"
#include "net80211/osi_funcs.h"

extern void wifi_log(unsigned, unsigned, unsigned, const char *, ...);

/* The retail callee is the GCC IPA-SRA clone in ieee80211_ht.o. */
extern void stop_age_timer(void)
    __asm__("ieee80211_ampdu_stop_age_timer.isra.0");

void ieee80211_ht_deattach(struct net80211_vap *vap)
{
    uint8_t active;
    uint8_t *primary;

    if (vap == NULL) {
        wifi_log(1, 0x800, 1, "%s %d\n", "ieee80211_ht.c", 333);
        for (;;) {
        }
    }

    vap->flags_ht = 0;
    vap->htcaps = 0;
    vap->ampdu_params = 0;

    active = g_ic.ampdu_age_timer_vif_mask;
    primary = g_ic.sta_vif;

    if (active == 0)
        return;

    active = (uint8_t)(active & ~(1u << (primary != (uint8_t *)vap)));
    g_ic.ampdu_age_timer_vif_mask = active;

    if (active == 0) {
        stop_age_timer();
        g_osi_funcs_p->_timer_done(g_ic.ampdu_age_timer);
    }
}
