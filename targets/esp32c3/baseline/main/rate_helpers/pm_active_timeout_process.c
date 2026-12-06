/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint8_t g_pm[584];
extern uint8_t g_pm_cnt[];

/* RV32 ABI views of the argument and result in a0. */
extern uint32_t ppCheckTxIdle(uint32_t);
extern uint32_t pm_enable_active_timer(uint32_t);
extern uint32_t pm_go_to_sleep(uint32_t);

typedef uint32_t alias_u32 __attribute__((__may_alias__));

static uint32_t pm_active_timeout_impl(uint32_t a0)
    __asm__("pm_active_timeout_impl") __attribute__((__used__, __noinline__));

static uint32_t pm_active_timeout_impl(uint32_t a0)
{
    volatile alias_u32 *const counter =
        (volatile alias_u32 *)(g_pm_cnt + 20);
    const volatile uint8_t *const pm = g_pm;

    *counter = *counter + 1u;

    if (pm[14] == 0 || pm[15] == 0 || pm[16] != 0 || pm[1] != 0)
        return a0;

    if (pm[20] != 0)
        return pm_enable_active_timer(a0);

    a0 = ppCheckTxIdle(1u);
    if (a0 != 0)
        return pm_enable_active_timer(a0);

    return pm_go_to_sleep(a0);
}

/* The original can return the incoming a0 despite its void parameter list. */
#ifndef __riscv
uint32_t pm_active_timeout_process(void) { return pm_active_timeout_impl(0); }
#else /* __riscv */
__attribute__((__naked__))
uint32_t pm_active_timeout_process(void)
{
    __asm__("tail pm_active_timeout_impl");
}
#endif /* __riscv */
