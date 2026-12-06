/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include "net80211/osi_funcs.h"

extern uint8_t candidate_monitor_timer[20];

void candidate_monitor_timer_stop(void)
{
    g_osi_funcs_p->_timer_disarm(candidate_monitor_timer);
}
