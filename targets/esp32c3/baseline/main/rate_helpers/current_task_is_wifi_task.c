/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include "net80211/osi_funcs.h"

extern void *s_wifi_task_hdl;

int current_task_is_wifi_task(void)
{
    return g_osi_funcs_p->_task_get_current_task() == s_wifi_task_hdl;
}
