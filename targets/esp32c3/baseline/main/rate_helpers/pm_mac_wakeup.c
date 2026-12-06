/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint32_t wdev_mac_wakeup(void);

uint32_t pm_mac_wakeup(void)
{
    return wdev_mac_wakeup();
}
