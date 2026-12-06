/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include "net80211/chm.h"
#include "net80211/osi_funcs.h"

void chm_deinit(void)
{
    g_osi_funcs_p->_timer_done(g_chm->min_timer);
    g_osi_funcs_p->_timer_done(g_chm->max_timer);
}
