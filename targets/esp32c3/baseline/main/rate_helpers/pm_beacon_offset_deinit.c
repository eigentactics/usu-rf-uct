/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include "net80211/osi_funcs.h"
#include "pp/beacon_offset.h"

extern void pm_beacon_offset_reset(void);

void pm_beacon_offset_deinit(void)
{
    g_osi_funcs_p->_timer_disarm(&s_pm_beacon_offset.resample_timer);
    g_osi_funcs_p->_timer_done(&s_pm_beacon_offset.resample_timer);
    pm_beacon_offset_reset();
}
