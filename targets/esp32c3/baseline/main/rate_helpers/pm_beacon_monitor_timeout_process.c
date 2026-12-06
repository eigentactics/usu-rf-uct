/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>

#include "net80211/osi_funcs.h"
#include "pp/pm.h"

/* Read as a pointer table, as this body always has. */
extern void **pm_bmon_osi_table __asm__("g_osi_funcs_p");
extern void pm_beacon_add_loss_counter(uint32_t);
extern void hal_clear_rx_beacon_pti(void);
extern void pm_sleep(void);

/* The original tail call leaves wifi_gpio_debug's outgoing a0 as the result. */
extern uint32_t wifi_gpio_debug_a0(uint32_t, uint32_t)
    __asm__("wifi_gpio_debug");

typedef int16_t pm_s16 __attribute__((__may_alias__));
typedef uint16_t pm_u16 __attribute__((__may_alias__));

#define PM_FIELD(field) offsetof(struct pm, field)

/* The beacon monitor timer's handler; `context` is &g_pm, read through a
   byte view with the pinned struct pm offsets. */
uint32_t pm_beacon_monitor_timeout_process(uint32_t context)
{
    volatile uint8_t *pm = (volatile uint8_t *)(uintptr_t)context;

    if (pm[PM_FIELD(beacon_monitor_enable)] == 0 ||
        pm[PM_FIELD(tbtt_quick_wake)] != 0 || pm[PM_FIELD(started)] == 0)
        return context;

    pm_beacon_add_loss_counter(context);

    if (pm[PM_FIELD(state)] == PM_STATE_DREAM) {
        int32_t count = *(volatile pm_s16 *)(pm + PM_FIELD(beacon_monitor_lost_count));
        int32_t limit = *(volatile pm_s16 *)(pm + PM_FIELD(beacon_monitor_loss_threshold));
        uint16_t next = (uint16_t)(count + 1);

        *(volatile pm_u16 *)(pm + PM_FIELD(beacon_monitor_lost_count)) = next;
        if (count < limit) {
            uint32_t step = pm[PM_FIELD(beacon_monitor_delta_loss_timeout)];

            pm[PM_FIELD(awaiting_beacon)] = 0;
            pm[PM_FIELD(beacon_monitor_loss_extension)] = (uint8_t)(step * (uint32_t)next);

            void **table = *(void **volatile *)&pm_bmon_osi_table;
            void *entry = ((void *volatile *)table)[
                offsetof(struct wifi_osi_funcs, _coex_wifi_release) / sizeof(void *)];
            ((void (*)(uint32_t))entry)(0);
            hal_clear_rx_beacon_pti();
            pm_sleep();
        }
    }

    return wifi_gpio_debug_a0(2, 2);
}
