/*
 * SPDX-FileCopyrightText: Espressif Systems (Shanghai) CO LTD
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 * Derived from Espressif ESP-IDF v6.1.1 (prebuilt radio libraries or linker scripts); modified. See NOTICE.
 */
#include <stdint.h>
#ifdef __riscv

#endif /* __riscv */
extern uint8_t g_pm[584];
extern void **ptr_beacon_offset_funcs;
#ifndef __riscv
extern uint32_t pm_update_at_next_beacon(void);
#endif /* ! __riscv */

#ifdef __riscv
__attribute__((naked))
#endif /* __riscv */
uint32_t pm_on_sample_beacon(void)
{
#ifndef __riscv
    volatile uint8_t *pm = g_pm;
    if (pm[14] == 0 || pm[360] == 0 || pm[468] != 0)
        return 0;
    void (*fn0)(void) = (void (*)(void))ptr_beacon_offset_funcs[0];
    if (fn0 != 0) fn0();
    uint32_t (*fn3)(void) = (uint32_t (*)(void))ptr_beacon_offset_funcs[3];
    if (fn3 != 0 && fn3() != 0)
        return pm_update_at_next_beacon();
    return 0;
#else /* __riscv */
    /* Keep a0 live across paths that do not explicitly set a return value. */
    __asm__(
        "lui  a5, %hi(g_pm)\n"
        "addi a5, a5, %lo(g_pm)\n"
        "lbu  a4, 14(a5)\n"
        "beqz a4, 3f\n"
        "lbu  a4, 360(a5)\n"
        "beqz a4, 3f\n"
        "lbu  a5, 468(a5)\n"
        "bnez a5, 3f\n"

        "addi sp, sp, -16\n"
        "sw   s0, 8(sp)\n"
        "lui  s0, %hi(ptr_beacon_offset_funcs)\n"
        "lw   a5, %lo(ptr_beacon_offset_funcs)(s0)\n"
        "sw   ra, 12(sp)\n"
        "lw   a5, 0(a5)\n"
        "beqz a5, 1f\n"
        "jalr ra, 0(a5)\n"

        "1:\n"
        "lw   a5, %lo(ptr_beacon_offset_funcs)(s0)\n"
        "lw   a5, 12(a5)\n"
        "beqz a5, 2f\n"
        "jalr ra, 0(a5)\n"
        "beqz a0, 2f\n"
        "lw   s0, 8(sp)\n"
        "lw   ra, 12(sp)\n"
        "addi sp, sp, 16\n"
        "tail pm_update_at_next_beacon\n"

        "2:\n"
        "lw   ra, 12(sp)\n"
        "lw   s0, 8(sp)\n"
        "addi sp, sp, 16\n"
        "3:\n"
        "ret\n"
    );
#endif /* __riscv */
}
