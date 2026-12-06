/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include "pp/pm.h"

/* esp_coex/include/private/esp_coexist_debug.h */
extern void pm_update_by_connectionless_status(void);

void pm_connectionless_module_set_wake_interval(uint16_t interval)
{
    g_pm.connectionless_wake_interval = interval;
    pm_update_by_connectionless_status();
}
