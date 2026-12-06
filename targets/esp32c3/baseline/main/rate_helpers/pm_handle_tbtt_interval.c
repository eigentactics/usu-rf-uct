/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint8_t g_pm[584];
extern void pm_update_at_next_beacon(void);
extern void wifi_log(unsigned, unsigned, unsigned, const char *, ...);

static uint32_t rv32_remu(uint32_t dividend, uint32_t divisor)
{
    return divisor == 0 ? dividend : dividend % divisor;
}

static uint32_t pm_tbtt_scale(void)
{
    return (uint32_t)g_pm[52]
         | ((uint32_t)g_pm[53] << 8)
         | ((uint32_t)g_pm[54] << 16)
         | ((uint32_t)g_pm[55] << 24);
}

uint32_t pm_handle_tbtt_interval(uint32_t interval, uint32_t beacon_addr)
{
    if (beacon_addr == 0) {
        pm_update_at_next_beacon();
        return pm_tbtt_scale();
    }

    const uint8_t *beacon = (const uint8_t *)(uintptr_t)beacon_addr;
    uint32_t beacon_period = beacon[3];
    uint32_t pm_period = g_pm[11];

    if (beacon_period != pm_period &&
        !(beacon_period == 0 && pm_period == 1)) {
        wifi_log(6u, 0x1000u, 1u, "%s %d", "pm.c", 0x837);
        for (;;) {
        }
    }

    if (rv32_remu(interval, pm_period) != 0 &&
        rv32_remu(pm_period, interval) != 0) {
        return interval * pm_tbtt_scale();
    }

    if (rv32_remu(beacon[2], interval) == 0) {
        return interval * pm_tbtt_scale();
    }

    pm_update_at_next_beacon();
    return rv32_remu(beacon[2], interval) * pm_tbtt_scale();
}
