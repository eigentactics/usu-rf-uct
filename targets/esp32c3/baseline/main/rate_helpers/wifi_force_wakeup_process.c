/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern int pm_wake_up(void);
extern int pm_wake_done(void);

int wifi_force_wakeup_process(void *arg)
{
    if (((const uint8_t *)arg)[8] != 0)
        return pm_wake_up();

    return pm_wake_done();
}
