/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#ifdef __riscv

#endif /* __riscv */
extern uint8_t g_pm[584];
extern uint32_t pm_disconnected_sleep(void);

#ifdef __riscv
__attribute__((naked))
#endif /* __riscv */
uint32_t pm_disconnected_sleep_delay_timeout_process(void)
{
#ifndef __riscv
    volatile uint8_t *pm = g_pm;
    uint8_t st = pm[289];
    pm[440] = 0;
    if (st == 2u)
        return pm_disconnected_sleep();
    return 0;
#else /* __riscv */
    /* The direct return leaves the incoming value in a0 unchanged. */
    __asm__(
        "lla  a5, g_pm\n\t"
        "lbu  a4, 289(a5)\n\t"
        "sb   zero, 440(a5)\n\t"
        "li   a5, 2\n\t"
        "bne  a4, a5, 1f\n\t"
        "tail pm_disconnected_sleep\n\t"
        "1: ret\n\t"
    );
#endif /* __riscv */
}
