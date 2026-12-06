/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include "net80211/ht.h"
#include "net80211/ic.h"

extern void ieee80211_ampdu_start_age_timer(uint32_t);
extern int __ctzsi2(uint32_t);

/* Both callees are GCC IPA-SRA clones in retail ieee80211_ht.o. */
extern void ampdu_age_bss(struct net80211_node *, int32_t *)
    __asm__("ieee80211_ampdu_age_bss.isra.0");
extern void ampdu_stop_age_timer(void)
    __asm__("ieee80211_ampdu_stop_age_timer.isra.0");

/* Same sentinel as ieee80211_ampdu_age_bss(): nothing is waiting. */
#define AMPDU_AGE_NONE 600000
#define AMPDU_AGE_MIN  100000

void ieee80211_ampdu_age_all(void)
{
    struct net80211_vap *sta = net80211_sta_vap();
    struct net80211_vap *ap = net80211_ap_vap();
    int32_t minimum = AMPDU_AGE_NONE;
    int32_t age;

    if (sta != NULL) {
        ampdu_age_bss(sta->bss, &age);
        minimum = age;
    }

    if (ap != NULL) {
        uint32_t pending = ap->node_bitmap;

        while (pending != 0) {
            unsigned bit = (unsigned)__ctzsi2(pending);

            ampdu_age_bss(*net80211_ap_node_slot(ap, bit), &age);
            if (age < minimum)
                minimum = age;

            pending &= ~(UINT32_C(1) << bit);
        }
    }

    ampdu_stop_age_timer();

    if (minimum != AMPDU_AGE_NONE) {
        if (minimum < AMPDU_AGE_MIN)
            minimum = AMPDU_AGE_MIN;
        ieee80211_ampdu_start_age_timer((uint32_t)minimum);
    }
}
