/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include "net80211/osi_funcs.h"
#include "pp/pm.h"

void pm_disable_active_timer(void)
{
    g_osi_funcs_p->_timer_disarm(&g_pm.active_timer);
}
