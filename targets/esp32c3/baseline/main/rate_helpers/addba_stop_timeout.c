/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include "net80211/ht.h"
#include "net80211/osi_funcs.h"

void addba_stop_timeout(struct ieee80211_tx_ampdu *tap)
{
    void *timer = tap->txa_timer;

    g_osi_funcs_p->_timer_disarm(timer);
    g_osi_funcs_p->_timer_done(timer);
}
