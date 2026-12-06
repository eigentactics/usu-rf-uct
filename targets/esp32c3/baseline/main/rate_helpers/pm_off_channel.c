/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

#include "pp/mac_regs.h"
#include "pp/pm.h"

extern void **g_osi_funcs_p;

#define PM_BYTES ((volatile uint8_t *)(void *)&g_pm)
#define PM_CFG_BYTES ((const volatile uint8_t *)(const void *)&g_pm_cfg)
#define PM_OFFSET(field) offsetof(struct pm, field)
#define PM_CFG_OFFSET(field) offsetof(struct pm_cfg, field)

/*
 * These declarations model the RV32 a0 register at each call boundary.
 * For a callee with no formal argument, the input simply preserves a0.
 * The result captures a0 even if the callee has no formal return value.
 */
extern uint32_t disable_active_timer_a0(uint32_t)
    __asm__("pm_disable_active_timer");
extern uint32_t wake_up_a0(uint32_t)
    __asm__("pm_wake_up");
extern uint32_t dream_a0(uint32_t)
    __asm__("pm_dream");
extern uint32_t send_nullfunc_a0(uint32_t)
    __asm__("pm_send_nullfunc");
extern uint32_t disable_sta_beacon_filter_a0(uint32_t)
    __asm__("hal_disable_sta_beacon_filter");
extern uint32_t update_rx_beacon_pti_a0(uint32_t)
    __asm__("pm_coex_update_rx_beacon_pti");

#ifndef __riscv
static uint32_t call_osi_a0(uint32_t a0, void *target) { return ((uint32_t (*)(uint32_t))target)(a0); }
#else /* __riscv */
static uint32_t __attribute__((naked, noinline))
call_osi_a0(uint32_t a0 __attribute__((unused)),
            void *target __attribute__((unused)))
{
    __asm__ volatile ("jr a1");
}
#endif /* __riscv */

static uint32_t query_osi_a0(uint32_t a0)
{
    void **table = *(void **volatile *)&g_osi_funcs_p;
    void *target = ((void *volatile *)table)[100];
    return call_osi_a0(a0, target);
}

static uint32_t pm_off_channel_body(uint32_t)
    __asm__("pm_off_channel_body")
    __attribute__((used, noinline));

static uint32_t pm_off_channel_body(uint32_t a0)
{
    volatile uint8_t *const pm = PM_BYTES;
    const volatile uint8_t *const cfg = PM_CFG_BYTES;

    if (pm[PM_OFFSET(disconnected_state)] <= PM_DISCONNECTED_ENABLED &&
        pm[PM_OFFSET(started)] == 0)
        goto clear_pending;
    if (pm[PM_OFFSET(on_channel)] == 0)
        goto clear_pending;

    a0 = disable_active_timer_a0(a0);
    if (pm[PM_OFFSET(started)] == 0) {
        a0 = wake_up_a0(a0);
        goto clear_pending;
    }

    uint8_t mode = pm[PM_OFFSET(state)];
    pm[PM_OFFSET(reserved_21e)] = 1;

    if (mode == PM_STATE_WAKE ||
        (mode == PM_STATE_DREAM && pm[PM_OFFSET(wake_null_pending)] != 0)) {
        a0 = query_osi_a0(a0);
        if (a0 != 0)
            pm[PM_OFFSET(wake_deferred)] = 1;
        pm[PM_OFFSET(send_wake_null_on_channel)] = 1;

        if (mode == PM_STATE_WAKE) {
            a0 = dream_a0(a0);
            volatile uint32_t *const reg =
                (volatile uint32_t *)(uintptr_t)WIFI_MAC_TXQ_BLOCK_REG;
            *reg = *reg | WIFI_MAC_TXQ_BLOCK_SLEEP_MASK;
        }

        if (pm[PM_OFFSET(sleep_null_pending)] == 0)
            a0 = send_nullfunc_a0(1);
    } else if (mode != PM_STATE_DREAM) {
        a0 = dream_a0(a0);
    }

    if (cfg[PM_CFG_OFFSET(hw_beacon_filter)] != 0)
        a0 = disable_sta_beacon_filter_a0(a0);
    a0 = update_rx_beacon_pti_a0(0);
    a0 = wake_up_a0(a0);
    pm[PM_OFFSET(on_channel)] = 0;
    pm[PM_OFFSET(reserved_21e)] = 0;
    return a0;

clear_pending:
    pm[PM_OFFSET(on_channel)] = 0;
    return a0;
}

/* The original can return without ever writing the incoming a0. */
#ifndef __riscv
uint32_t pm_off_channel(void) { return pm_off_channel_body(0); }
#else /* __riscv */
uint32_t __attribute__((naked)) pm_off_channel(void)
{
    __asm__ volatile ("tail pm_off_channel_body");
}
#endif /* __riscv */
