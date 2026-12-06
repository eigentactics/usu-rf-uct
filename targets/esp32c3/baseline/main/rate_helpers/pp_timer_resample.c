/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include "pp/beacon_offset.h"
#include "pp/timer.h"

int pp_timer_resample(struct pp_timer_event *event)
{
    if (ptr_beacon_offset_funcs->resample_timeout_process != NULL)
        ptr_beacon_offset_funcs->resample_timeout_process(event->arg);
    return 1;
}
