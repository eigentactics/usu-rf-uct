/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include "net80211/osi_funcs.h"
#include "pp/pm.h"

extern void pm_beacon_monitor_tbtt_stop(struct pm *pm);

void pm_disable_beacon_monitor_timer(struct pm *pm)
{
    if (!pm->beacon_monitor_enable || pm->tbtt_quick_wake || !pm->started)
        return;
    g_osi_funcs_p->_timer_disarm(&pm->beacon_monitor_timer);
    pm_beacon_monitor_tbtt_stop(pm);
    pm->beacon_monitor_lost_count = 0;
    pm->beacon_monitor_loss_extension = 0;
}
