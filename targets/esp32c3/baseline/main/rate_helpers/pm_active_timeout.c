/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include "pp/timer.h"

void pm_active_timeout(void *arg)
{
    (void)arg;
    pp_timer_process(PP_TIMER_ACTIVE, NULL);
}
