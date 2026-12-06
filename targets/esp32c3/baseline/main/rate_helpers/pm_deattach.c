/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

#include "net80211/osi_funcs.h"
#include "pp/pm.h"

/* The original forwards the raw a0 value left by this call. */
extern uint32_t hal_set_sta_tsf_wakeup(uint32_t enable);

static uint32_t pm_deattach_impl(uint32_t incoming_a0)
    __asm__("pm_deattach_impl");

static __attribute__((used, noinline))
uint32_t pm_deattach_impl(uint32_t incoming_a0)
{
    /* The timers pm_attach() binds, in the order retail releases them. */
    static const uint16_t timers[] = {
        offsetof(struct pm, dream_timer),
        offsetof(struct pm, active_timer),
        offsetof(struct pm, sleep_delay_timer),
        offsetof(struct pm, coex_slice_timer),
        offsetof(struct pm, disconnected_sleep_delay_timer),
        offsetof(struct pm, connectionless_wake_interval_timer),
        offsetof(struct pm, connectionless_wake_window_timer),
        offsetof(struct pm, beacon_monitor_timer),
        offsetof(struct pm, keep_alive_timer),
        offsetof(struct pm, coex_restart_timer),
    };

    if (g_pm.attached != 1)
        return incoming_a0;

    for (unsigned i = 0; i < sizeof timers / sizeof timers[0]; ++i)
        g_osi_funcs_p->_timer_done((uint8_t *)&g_pm + timers[i]);

    uint32_t result = hal_set_sta_tsf_wakeup(1);
    g_pm.attached = 0;
    return result;
}

/* The inactive path returns with the caller's a0 unchanged, even though
   the public prototype declares no arguments. Pass that register through. */
#ifndef __riscv
uint32_t pm_deattach(void) { return pm_deattach_impl(0); }
#else /* __riscv */
__attribute__((naked))
uint32_t pm_deattach(void)
{
    __asm__("tail pm_deattach_impl");
}
#endif /* __riscv */
