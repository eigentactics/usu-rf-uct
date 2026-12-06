/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include "pp/timer.h"

extern void pm_noise_check_process(void *arg);

int pp_timer_noise_check(struct pp_timer_event *event)
{
    pm_noise_check_process(event->arg);
    return 1;
}
