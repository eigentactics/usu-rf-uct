/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

#include "pp/pm.h"

extern void pm_on_sample_beacon(uint32_t duration);

/* wifi_log() is void; the original returns whatever it leaves in a0. */
extern uint32_t wifi_log_a0(unsigned, unsigned, unsigned, const char *, ...)
    __asm__("wifi_log");

uint32_t pm_set_beacon_duration(uint32_t duration)
{
    if (g_pm.beacon_duration == duration)
        return duration;

    if (g_pm.beacon_duration == 0)
        pm_on_sample_beacon(duration);

    uint32_t result = wifi_log_a0(1u, 0x1000u, 4u, "bcnd: %lu -> %lu",
                                  g_pm.beacon_duration, duration);
    g_pm.beacon_duration = duration;
    return result;
}
