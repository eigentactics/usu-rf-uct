/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>

#include "net80211/osi_funcs.h"
#include "pp/pm.h"

extern uint8_t g_mesh_is_started;

uint32_t pm_enable_disconnected_sleep_delay_timer(void);

/* Calls `entry` (_timer_arm_us) and keeps the a0 it leaves. */
extern uint32_t pm_delay_arm_raw(void *timer, uint32_t delay,
                                 uint32_t repeat, void *entry)
    __asm__("pm_delay_arm_raw");

static uint32_t pm_delay_timer_impl(uint32_t incoming_a0)
    __asm__("pm_delay_timer_impl") __attribute__((used, noinline));

static uint32_t pm_delay_timer_impl(uint32_t incoming_a0)
{
    if (g_pm.disconnected_state != PM_DISCONNECTED_AWAKE || g_mesh_is_started != 0)
        return incoming_a0;

    struct pm_timer *timer = &g_pm.disconnected_sleep_delay_timer;
    g_osi_funcs_p->_timer_disarm(timer);

    uint32_t result = pm_delay_arm_raw(timer, 1000, 0,
                                       (void *)g_osi_funcs_p->_timer_arm_us);
    g_pm.sleep_delay_armed = 1;
    return result;
}

/*
 * The early exit leaves a0 unchanged despite the void parameter list.
 * The arm path returns the callback's raw a0, even if the callback is void.
 */
#ifndef __riscv
uint32_t pm_enable_disconnected_sleep_delay_timer(void) { return pm_delay_timer_impl(0); }
uint32_t pm_delay_arm_raw(void *t, uint32_t d, uint32_t r, void *fn) { return ((uint32_t (*)(void *, uint32_t, uint32_t))fn)(t, d, r); }
#else /* __riscv */
__asm__(
    ".pushsection .text.pm_enable_disconnected_sleep_delay_timer,\"ax\",@progbits\n"
    ".p2align 1\n"
    ".globl pm_enable_disconnected_sleep_delay_timer\n"
    ".type pm_enable_disconnected_sleep_delay_timer,@function\n"
    "pm_enable_disconnected_sleep_delay_timer:\n"
    "    tail pm_delay_timer_impl\n"
    ".size pm_enable_disconnected_sleep_delay_timer, .-pm_enable_disconnected_sleep_delay_timer\n"
    ".popsection\n"
    ".pushsection .text.pm_delay_arm_raw,\"ax\",@progbits\n"
    ".p2align 1\n"
    ".type pm_delay_arm_raw,@function\n"
    "pm_delay_arm_raw:\n"
    "    jr a3\n"
    ".size pm_delay_arm_raw, .-pm_delay_arm_raw\n"
    ".popsection\n"
);
#endif /* __riscv */
