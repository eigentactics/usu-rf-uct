/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include "net80211/osi_funcs.h"
#include "pp/beacon_offset.h"

extern void pm_beacon_offset_reset(void);
extern void pm_beacon_offset_resample_timeout(void *);

void pm_beacon_offset_init(void)
{
    pm_beacon_offset_reset();
    g_osi_funcs_p->_timer_setfn(&s_pm_beacon_offset.resample_timer,
                                pm_beacon_offset_resample_timeout, NULL);
}
