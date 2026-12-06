/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

#include "pp/pm.h"

/* Registered by pm_register_pm_tx_null_cb(). */
extern void *g_pm_tx_null_func;
extern void wifi_gpio_debug(uint32_t, uint32_t);

/* Queue a null frame with the power-management bit set to `sleep`. */
uint32_t pm_send_nullfunc(uint32_t sleep)
{
    typedef uint32_t (*tx_null_fn)(uint32_t, uint32_t, uint32_t);
    uint8_t saved_sleep = g_pm.sleep_null_pending;
    uint8_t saved_wake = g_pm.wake_null_pending;

    if (sleep != 0) {
        g_pm.sleep_null_pending = 1;
        g_pm.wake_null_pending = 0;
    } else {
        g_pm.wake_null_pending = 1;
        g_pm.sleep_null_pending = 0;
    }

    wifi_gpio_debug(6, sleep + UINT32_C(2));

    uint32_t result = ((tx_null_fn)g_pm_tx_null_func)(sleep, 0, 0);

    if (result == 0) {
        g_pm.sleep_null_pending = saved_sleep;
        g_pm.wake_null_pending = saved_wake;
    }

    return result;
}
