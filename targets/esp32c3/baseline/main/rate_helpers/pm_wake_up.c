/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

#include "pp/pm.h"

extern uint32_t pm_disable_sleep_delay_timer(void);
extern uint32_t pm_dream(void);
extern uint32_t pm_disable_disconnected_sleep_delay_timer(void);
extern uint32_t pm_disconnected_wake(void);

uint32_t pm_wake_up(void)
{
    uint32_t result;

    /* The original leaves the last callee's a0 value as its return value. */
    if (g_pm.started) {
        result = pm_disable_sleep_delay_timer();
        if (g_pm.state == PM_STATE_SLEEP)
            result = pm_dream();
    } else {
        pm_disable_disconnected_sleep_delay_timer();
        result = pm_disconnected_wake();
    }

    g_pm.wake_refs++;
    return result;
}
