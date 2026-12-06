/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include "pp/timer.h"

extern void pm_connectionless_wake_interval_timeout_process(void *arg);

int pp_timer_connectionless_wake_interval(struct pp_timer_event *event)
{
    pm_connectionless_wake_interval_timeout_process(event->arg);
    return 1;
}
