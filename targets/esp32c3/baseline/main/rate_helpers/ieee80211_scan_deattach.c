/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

#include "net80211/osi_funcs.h"
#include "net80211/scan.h"

void ieee80211_scan_deattach(void)
{
    g_osi_funcs_p->_timer_done(g_scan->inter_chan_timer);
    g_osi_funcs_p->_timer_done(g_scan->oper_chan_timer);
}
