/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include <string.h>

extern void pm_connectionless_module_set_wake_interval(uint16_t);

int wifi_configure_wake_interval_process(void *arg)
{
    uint16_t interval;

    memcpy(&interval, (const unsigned char *)arg + 12, sizeof interval);
    pm_connectionless_module_set_wake_interval(interval);
    return 0;
}
