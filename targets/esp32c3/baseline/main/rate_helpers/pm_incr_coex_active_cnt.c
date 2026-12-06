/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#ifdef __riscv

#endif /* __riscv */
extern uint8_t g_pm[584];
#ifdef __riscv

/* The original leaves a0 unchanged, so preserve the incoming return register. */
__attribute__((naked))
#endif /* __riscv */
uint32_t pm_incr_coex_active_cnt(void)
{
#ifndef __riscv
    volatile uint32_t *cnt = (volatile uint32_t *)(g_pm + 76);
    uint32_t v = *cnt + 1u;
    if (v == 0) v = 1u;
    *cnt = v;
    return 0;
#else /* __riscv */
    __asm__(
        "lui  a4, %hi(g_pm)\n\t"
        "addi a4, a4, %lo(g_pm)\n\t"
        "lw   a5, 76(a4)\n\t"
        "addi a5, a5, 1\n\t"
        "bnez a5, 1f\n\t"
        "li   a5, 1\n\t"
        "1:\n\t"
        "sw   a5, 76(a4)\n\t"
        "ret\n\t"
    );
#endif /* __riscv */
}
