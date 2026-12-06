/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#ifdef __riscv

#endif /* __riscv */
extern uint8_t wDevCtrl[56];
extern void wDev_remove_KeyEntry(uint8_t, uint8_t);

#ifndef __riscv
void wDev_remove_KeyEntry_all_cnx(uint8_t cnx, uint32_t keep_mask)
#else /* __riscv */
/*
 * The original reads the full incoming a1 despite the one-argument
 * prototype. Each removal call also receives a1 as left by the preceding
 * code, so the loop must not reload it between calls.
 */
__attribute__((naked))
void wDev_remove_KeyEntry_all_cnx(uint8_t cnx __attribute__((unused)))
#endif /* __riscv */
{
#ifndef __riscv
    uint32_t cur = *(const volatile uint32_t *)(wDevCtrl + 12u + ((uint32_t)cnx + 4u) * 4u);
    uint32_t del = (~keep_mask) & cur;
    for (uint8_t i = 0; i < 25u; i++) {
        if (del & (1u << i))
            wDev_remove_KeyEntry(i, 0);
    }
#else /* __riscv */
    __asm__(
        "addi a0, a0, 4\n\t"
        "lla  a5, wDevCtrl\n\t"
        "slli a0, a0, 2\n\t"
        "add  a5, a5, a0\n\t"
        "lw   a5, 12(a5)\n\t"

        "addi sp, sp, -32\n\t"
        "not  a1, a1\n\t"
        "sw   s0, 24(sp)\n\t"
        "sw   s1, 20(sp)\n\t"
        "sw   s2, 16(sp)\n\t"
        "sw   s3, 12(sp)\n\t"
        "sw   ra, 28(sp)\n\t"
        "and  s1, a1, a5\n\t"
        "li   s0, 0\n\t"
        "li   s3, 1\n\t"
        "li   s2, 25\n\t"

        "1:\n\t"
        "sll  a5, s3, s0\n\t"
        "and  a5, a5, s1\n\t"
        "beqz a5, 2f\n\t"
        "mv   a0, s0\n\t"
        "call wDev_remove_KeyEntry\n\t"
        "2:\n\t"
        "addi s0, s0, 1\n\t"
        "bne  s0, s2, 1b\n\t"

        "lw   ra, 28(sp)\n\t"
        "lw   s0, 24(sp)\n\t"
        "lw   s1, 20(sp)\n\t"
        "lw   s2, 16(sp)\n\t"
        "lw   s3, 12(sp)\n\t"
        "addi sp, sp, 32\n\t"
        "ret\n\t"
    );
#endif /* __riscv */
}
