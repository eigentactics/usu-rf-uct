/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include "net80211/osi_funcs.h"
#include "pp/pm.h"

void pm_beacon_monitor_tbtt_stop(struct pm *pm)
{
    g_osi_funcs_p->_timer_disarm(pm->beacon_monitor_tbtt_timer);
}
