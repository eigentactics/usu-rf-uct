/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#ifdef __riscv

#endif /* __riscv */
extern uint8_t g_pm[584];
#ifndef __riscv
extern uint32_t pm_sleep(void);
extern uint32_t pm_disconnected_sleep(void);
#endif /* ! __riscv */

#ifdef __riscv
__attribute__((naked))
#endif /* __riscv */
uint32_t pm_wake_done(void)
{
#ifndef __riscv
    volatile uint8_t *pm = g_pm;
    volatile uint32_t *refs = (volatile uint32_t *)(pm + 292);
    if (*refs != 0)
        *refs = *refs - 1u;
    if (pm[14] != 0) {
        if (*refs == 0 && pm[1] == 1u && pm[440] == 0)
            return pm_sleep();
    } else {
        if (*refs == 0 && pm[289] == 2u && pm[440] == 0)
            return pm_disconnected_sleep();
    }
    return 0;
#else /* __riscv */
    /* The direct return leaves the incoming value in a0 unchanged. */
    __asm__ volatile (
        "lui  a5, %hi(g_pm)\n"
        "addi a5, a5, %lo(g_pm)\n"
        "lw   a4, 292(a5)\n"
        "beqz a4, 1f\n"
        "addi a4, a4, -1\n"
        "sw   a4, 292(a5)\n"
        "1:\n"
        "lbu  a3, 14(a5)\n"
        "lw   a4, 292(a5)\n"
        "beqz a3, 2f\n"
        "bnez a4, 3f\n"
        "lbu  a3, 1(a5)\n"
        "li   a4, 1\n"
        "bne  a3, a4, 3f\n"
        "lbu  a5, 440(a5)\n"
        "bnez a5, 3f\n"
        "tail pm_sleep\n"
        "2:\n"
        "bnez a4, 3f\n"
        "lbu  a3, 289(a5)\n"
        "li   a4, 2\n"
        "bne  a3, a4, 3f\n"
        "lbu  a5, 440(a5)\n"
        "bnez a5, 3f\n"
        "tail pm_disconnected_sleep\n"
        "3:\n"
        "ret\n"
    );
#endif /* __riscv */
}
