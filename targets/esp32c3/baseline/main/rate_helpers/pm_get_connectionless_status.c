/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include "pp/pm.h"

/*
 * Returns the highest registered wake-window key when it is more than 5
 * below the module wake interval, 0 when no window is registered, -2 when
 * no wake interval is set and -1 otherwise.
 */
int32_t pm_get_connectionless_status(void)
{
    const struct pm_connectionless_node *const head = g_pm.connectionless_windows;

    if (head == NULL || head->window == NULL)
        return 0;
    if (g_pm.connectionless_wake_interval == 0)
        return -2;
    if ((int32_t)g_pm.connectionless_wake_interval - (int32_t)*head->window > 5)
        return *head->window;
    return -1;
}
