/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include "pp/pm.h"

void pm_set_sleep_min_active_time(uint32_t min_active_time)
{
    g_pm_cfg.sleep_min_active_time = min_active_time;
}
