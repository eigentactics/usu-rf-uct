/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#ifdef __riscv
#include <stddef.h>
#include <string.h>

#endif /* __riscv */
extern void ppEnqueueRxq(void *);
extern void pp_post(uint32_t, uint32_t);

#ifndef __riscv
void lmacRxDone(void *pkt)
#else /* __riscv */
__attribute__((naked))
void lmacRxDone(void)
#endif /* __riscv */
{
#ifndef __riscv
    ppEnqueueRxq(pkt);
    pp_post(17, 0);
#else /* __riscv */
    /* Forward the incoming a0 unchanged despite the void prototype. */
    __asm__ volatile (
        "addi sp, sp, -16\n\t"
        "sw ra, 12(sp)\n\t"
        "call ppEnqueueRxq\n\t"
        "lw ra, 12(sp)\n\t"
        "li a1, 0\n\t"
        "li a0, 17\n\t"
        "addi sp, sp, 16\n\t"
        "tail pp_post\n\t"
    );
#endif /* __riscv */
}
