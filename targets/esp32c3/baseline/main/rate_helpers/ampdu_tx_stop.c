/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include "net80211/ht.h"
#include "net80211/ic.h"
#include "net80211/osi_funcs.h"

extern void wifi_log(unsigned, unsigned, unsigned, const char *, ...);
extern void ic_ampdu_op(unsigned, unsigned, unsigned, unsigned, uint8_t *);
extern void addba_stop_timeout(struct ieee80211_tx_ampdu *);

void ampdu_tx_stop(struct net80211_node *ni, uint8_t tid)
{
    if (tid > 7) {
        wifi_log(1, 1024, 2, "invalid tid=%d", (unsigned)tid);
        return;
    }

    struct ieee80211_tx_ampdu **slot = &ni->tx_ampdu[tid];
    struct ieee80211_tx_ampdu *tap = *slot;
    if (tap == NULL)
        return;

    const uintptr_t vap = (uintptr_t)ni->vap;
    const uintptr_t primary = (uintptr_t)g_ic.sta_vif;
    const unsigned nonprimary = vap != primary;
    unsigned selector = 0;

    if (nonprimary &&
        (vap == (uintptr_t)g_ic.ap_vif || vap == (uintptr_t)g_ic.aux_vif))
        selector = ni->ap_index;

    ic_ampdu_op(nonprimary, selector, tap->txa_tid, 0, ni->macaddr);
    addba_stop_timeout(tap);
    g_osi_funcs_p->_free(tap);

    *slot = NULL;
}
