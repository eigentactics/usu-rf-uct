/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

#include "pp/pm.h"

#define PM_BYTES ((volatile uint8_t *)(void *)&g_pm)
#define PM_OFFSET(field) offsetof(struct pm, field)

/* ABI-level declarations: the *_a0 names expose the value carried in a0
 * across calls that do not explicitly load an argument in the original. */
extern void unblock_txq_a0(uint32_t) __asm__("hal_pm_unblock_txq");
extern uint32_t wake_done_a0(uint32_t) __asm__("pm_wake_done");
extern uint32_t enable_active_timer_a0(uint32_t)
    __asm__("pm_enable_active_timer");

extern void pm_coex_update_rx_beacon_pti(uint32_t);
extern uint32_t pm_go_to_wake(uint32_t, uint32_t);
extern uint32_t ppCheckTxConnTrafficIdle(uint32_t);

static uint32_t pm_on_channel_impl(uint32_t a0)
    __asm__("pm_on_channel_impl") __attribute__((used, noinline));

static uint32_t pm_on_channel_impl(uint32_t a0)
{
    volatile uint8_t *const pm = PM_BYTES;

    if ((pm[PM_OFFSET(disconnected_state)] <= PM_DISCONNECTED_ENABLED &&
         pm[PM_OFFSET(started)] == 0) || pm[PM_OFFSET(on_channel)] != 0) {
        pm[PM_OFFSET(on_channel)] = 1;
        return a0;
    }

    pm[PM_OFFSET(on_channel)] = 1;
    if (pm[PM_OFFSET(started)] == 0)
        return wake_done_a0(a0);

    if (pm[PM_OFFSET(wifi_slice)] != 0)
        unblock_txq_a0(a0);

    pm_coex_update_rx_beacon_pti(1);

    if (pm[PM_OFFSET(send_wake_null_on_channel)] != 0 ||
        pm[PM_OFFSET(wake_after_coex_stop)] != 0 ||
        pm[PM_OFFSET(wake_deferred)] != 0 ||
        ppCheckTxConnTrafficIdle(1) != 0) {
        a0 = pm_go_to_wake(0, 0);
        if (a0 != 0)
            pm[PM_OFFSET(send_wake_null_on_channel)] = 0;
    } else {
        a0 = 0;
        pm[PM_OFFSET(send_wake_null_on_channel)] = 0;
    }

    if (pm[PM_OFFSET(force_return_home_chan)] != 0)
        pm[PM_OFFSET(force_return_home_chan)] = 0;

    return enable_active_timer_a0(wake_done_a0(a0));
}

/* Capture the incoming a0 before any compiler-generated code can change it. */
#ifndef __riscv
uint32_t pm_on_channel(void) { return pm_on_channel_impl(0); }
#else /* __riscv */
__attribute__((naked))
uint32_t pm_on_channel(void)
{
    __asm__("tail pm_on_channel_impl");
}
#endif /* __riscv */
