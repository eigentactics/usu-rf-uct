/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include "net80211/ic.h"
#include "net80211/osi_funcs.h"

void ieee80211_ampdu_stop_age_timer(void)
{
    if (g_ic.ampdu_age_timer_running == 0)
        return;

    g_ic.ampdu_age_timer_running = 0;
    g_osi_funcs_p->_timer_disarm(g_ic.ampdu_age_timer);
}
