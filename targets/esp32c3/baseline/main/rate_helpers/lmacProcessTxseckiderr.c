/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#ifdef __riscv

#endif /* __riscv */
extern int lmacProcessTxopQComplete(void *, uint32_t);
extern void lmacEndFrameExchangeSequence(void *, uint8_t, uint8_t);

#ifndef __riscv
void lmacProcessTxseckiderr(void *ac, uint32_t a1)
#else /* __riscv */
/*
 * The original forwards the incoming a1 register unchanged to
 * lmacProcessTxopQComplete, even though the public prototype only
 * declares a0. A naked entry point preserves that register behavior.
 */
__attribute__((naked))
void lmacProcessTxseckiderr(void *ac)
#endif /* __riscv */
{
#ifndef __riscv
    if (((const volatile uint8_t *)ac)[29] <= 2u)
        (void)lmacProcessTxopQComplete(ac, a1);
    lmacEndFrameExchangeSequence(ac, 1, 0);
#else /* __riscv */
    __asm__ volatile(
        "addi sp, sp, -16\n\t"
        "sw s0, 8(sp)\n\t"
        "sw ra, 12(sp)\n\t"
        "lbu a4, 29(a0)\n\t"
        "li a5, 2\n\t"
        "mv s0, a0\n\t"
        "bltu a5, a4, 1f\n\t"
        "call lmacProcessTxopQComplete\n\t"
        "1:\n\t"
        "mv a0, s0\n\t"
        "lw s0, 8(sp)\n\t"
        "lw ra, 12(sp)\n\t"
        "li a2, 0\n\t"
        "li a1, 1\n\t"
        "addi sp, sp, 16\n\t"
        "tail lmacEndFrameExchangeSequence\n\t"
    );
#endif /* __riscv */
}
