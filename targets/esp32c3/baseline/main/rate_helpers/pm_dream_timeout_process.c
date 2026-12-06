/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

#include "pp/pm.h"

extern uint32_t pm_enable_sleep_delay_timer(void);

uint32_t pm_dream_timeout_process(void)
{
    g_pm.rx_buffered = 0;
    return pm_enable_sleep_delay_timer();
}
