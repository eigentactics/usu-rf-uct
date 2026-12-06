/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include "pp/timer.h"

extern void pm_beacon_monitor_tbtt_timeout_process(void *arg);

int pp_timer_beacon_monitor_tbtt(struct pp_timer_event *event)
{
    pm_beacon_monitor_tbtt_timeout_process(event->arg);
    return 1;
}
