/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include "pp/pm.h"

extern void pm_coex_pwr_update(void);

void pm_coex_pwr_configure(uint8_t value)
{
    g_pm_cfg.coex_pwr = value;
    pm_coex_pwr_update();
}
