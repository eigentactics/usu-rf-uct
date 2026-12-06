/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include "pp/pm.h"

uint32_t pm_get_keep_alive_time(void)
{
    return g_pm_cfg.keep_alive_time;
}
