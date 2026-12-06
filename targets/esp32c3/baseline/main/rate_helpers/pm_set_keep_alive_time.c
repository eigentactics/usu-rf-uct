/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include "pp/pm.h"

void pm_set_keep_alive_time(uint32_t time)
{
    g_pm_cfg.keep_alive_time = time;
}
