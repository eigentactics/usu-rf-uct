/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>
#include "net80211/ic.h"
#include "net80211/osi_funcs.h"
#include "net80211/vap.h"

void sta_reset_beacon_timeout(void)
{
    struct net80211_vap *sta = net80211_sta_vap();

    if (sta == NULL || sta->bss == NULL)
        return;

    if (sta->state != NET80211_S_RUN || sta->probe_recovery != 0)
        return;

    g_osi_funcs_p->_timer_disarm(sta->beacon_timer);
    g_osi_funcs_p->_timer_arm(sta->beacon_timer, (uint32_t)sta->inactive_time * 1000u, 0u);
}
