/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include "pp/timer.h"

uint32_t pm_connectionless_wake_window_timeout(void)
{
    return pp_timer_process(8u, (void *)0);
}
