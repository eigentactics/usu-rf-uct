/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>

#include "pp/mac_regs.h"
#include "pp/pm.h"

/* Byte views of g_pm and g_pm_cfg with their retail sizes; the offsets
   come from the pinned layouts. */
extern uint8_t pm_bcn_filter_pm[sizeof(struct pm)] __asm__("g_pm");
extern uint8_t pm_bcn_filter_cfg[sizeof(struct pm_cfg)] __asm__("g_pm_cfg");

typedef uint32_t pm_alias_u32 __attribute__((__may_alias__));

uint32_t pm_allow_to_enable_bcn_filter(void)
{
    const volatile uint8_t *cfg = pm_bcn_filter_cfg;
    const volatile uint8_t *pm = pm_bcn_filter_pm;

    if (cfg[offsetof(struct pm_cfg, hw_beacon_filter)] == 0 ||
        pm[offsetof(struct pm, on_channel)] == 0 ||
        pm[offsetof(struct pm, tbtt_update_pending)] != 0 ||
        pm[offsetof(struct pm, probing)] != 0)
        return 0;

    uint32_t base = *(const volatile pm_alias_u32 *)(pm + offsetof(struct pm, beacon_filter_time));
    uint32_t now = WIFI_MAC_REG32(WIFI_MAC_CLOCK_REG);
    uint32_t elapsed = now - base;
    uint32_t limit = *(const volatile pm_alias_u32 *)(cfg + offsetof(struct pm_cfg, beacon_filter_timeout));

    return elapsed <= limit;
}
