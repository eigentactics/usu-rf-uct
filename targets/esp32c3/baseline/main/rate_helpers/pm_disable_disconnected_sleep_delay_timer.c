/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include "net80211/osi_funcs.h"
#include "pp/pm.h"

void pm_disable_disconnected_sleep_delay_timer(void)
{
    g_pm.sleep_delay_armed = 0;
    g_osi_funcs_p->_timer_disarm(&g_pm.disconnected_sleep_delay_timer);
}
