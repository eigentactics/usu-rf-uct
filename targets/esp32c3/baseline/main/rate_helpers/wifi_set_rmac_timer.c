/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include "net80211/ic.h"
#include "net80211/osi_funcs.h"

extern void sta_set_rmac_restart(void);

void wifi_set_rmac_timer(uint32_t hours)
{
    void *timer = g_ic.rmac_timer;
    g_osi_funcs_p->_timer_disarm(timer);
    g_osi_funcs_p->_timer_done(timer);
    if (hours != 0) {
        g_osi_funcs_p->_timer_setfn(timer, (void *)sta_set_rmac_restart, NULL);
        g_osi_funcs_p->_timer_arm(timer, hours * UINT32_C(3600000), 0);
    }
}
