/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include "pp/timer.h"

extern void pm_disconnected_sleep_delay_timeout_process(void *arg);

int pp_timer_disconnected_sleep_delay(struct pp_timer_event *event)
{
    pm_disconnected_sleep_delay_timeout_process(event->arg);
    return 1;
}
