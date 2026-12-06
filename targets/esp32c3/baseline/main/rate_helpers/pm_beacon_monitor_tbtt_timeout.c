/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include "pp/timer.h"

void pm_beacon_monitor_tbtt_timeout(void *arg)
{
    pp_timer_process(PP_TIMER_BEACON_MONITOR_TBTT, arg);
}
