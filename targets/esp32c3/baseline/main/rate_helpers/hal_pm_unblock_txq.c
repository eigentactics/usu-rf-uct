/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#ifdef __riscv

/* The original leaves a0 unchanged, so preserve it through the return. */
__attribute__((naked))
#endif /* __riscv */
uint32_t hal_pm_unblock_txq(void)
{
#ifndef __riscv
    volatile uint32_t *reg = (volatile uint32_t *)(0x60034000u - 864u);
    *reg = *reg & 0xfff1ffffu;
    return 0;
#else /* __riscv */
    __asm__(
        "lui  a5, 0x60034\n\t"
        "addi a5, a5, -864\n\t"
        "lw   a4, 0(a5)\n\t"
        "lui  a3, 0xfff20\n\t"
        "addi a3, a3, -1\n\t"
        "and  a4, a4, a3\n\t"
        "sw   a4, 0(a5)\n\t"
        "ret"
    );
#endif /* __riscv */
}
