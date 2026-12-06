/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include "pp/pm.h"

void pm_set_sleep_wait_broadcast_data_time(uint32_t time)
{
    g_pm_cfg.sleep_wait_broadcast_data_time = time;
}
