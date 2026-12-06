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
#endif /* ! __riscv */

#ifdef __riscv
__attribute__((naked))
#endif /* __riscv */
uint32_t pm_sleep_delay_timeout_process(void)
{
#ifndef __riscv
    volatile uint8_t *pm = g_pm;
    uint8_t st = pm[1];
    pm[440] = 0;
    if (st == 1u)
        return pm_sleep();
    return 0;
#else /* __riscv */
    /* The non-sleep path returns with the incoming a0 unchanged. */
    __asm__(
        "lui a5, %hi(g_pm)\n\t"
        "addi a5, a5, %lo(g_pm)\n\t"
        "lbu a4, 1(a5)\n\t"
        "sb zero, 440(a5)\n\t"
        "li a5, 1\n\t"
        "bne a4, a5, 1f\n\t"
        "tail pm_sleep\n"
        "1:\n\t"
        "ret\n\t"
    );
#endif /* __riscv */
}
