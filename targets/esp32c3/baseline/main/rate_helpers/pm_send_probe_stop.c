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
#ifndef __riscv
extern uint32_t ppCheckTxConnTrafficIdle(uint32_t);
extern void pm_go_to_wake(uint32_t, uint32_t);
extern void pm_enable_active_timer(void);
extern uint32_t pm_wake_done(void);
#endif /* ! __riscv */

#ifdef __riscv
/* The early exit returns with the incoming a0 unchanged, even though
   the C prototype has no arguments. Keep the register flow explicit. */
__attribute__((naked))
#endif /* __riscv */
uint32_t pm_send_probe_stop(void)
{
#ifndef __riscv
    volatile uint8_t *pm = g_pm;
    if (pm[289] <= 1u && pm[14] == 0)
        return 0;
    if (pm[16] == 0)
        return 0;
    pm[16] = 0;
    if (pm[288] != 0 || pm[456] != 0 || pm[27] != 0 || ppCheckTxConnTrafficIdle(1) != 0)
        pm_go_to_wake(0, 0);
    pm_enable_active_timer();
    return pm_wake_done();
#else /* __riscv */
    __asm__(
        "lui   a5, %hi(g_pm)\n"
        "addi  a5, a5, %lo(g_pm)\n"
        "lbu   a3, 289(a5)\n"
        "li    a4, 1\n"
        "bltu  a4, a3, 1f\n"
        "lbu   a4, 14(a5)\n"
        "beqz  a4, 5f\n"

        "1:\n"
        "lbu   a4, 16(a5)\n"
        "beqz  a4, 5f\n"
        "addi  sp, sp, -16\n"
        "lbu   a4, 288(a5)\n"
        "sw    ra, 12(sp)\n"
        "sb    zero, 16(a5)\n"
        "bnez  a4, 2f\n"
        "lbu   a4, 456(a5)\n"
        "bnez  a4, 2f\n"
        "lbu   a5, 27(a5)\n"
        "bnez  a5, 2f\n"
        "li    a0, 1\n"
        "call  ppCheckTxConnTrafficIdle\n"
        "beqz  a0, 3f\n"

        "2:\n"
        "li    a0, 0\n"
        "li    a1, 0\n"
        "call  pm_go_to_wake\n"

        "3:\n"
        "call  pm_enable_active_timer\n"
        "lw    ra, 12(sp)\n"
        "addi  sp, sp, 16\n"
        "tail  pm_wake_done\n"

        "5:\n"
        "ret\n"
    );
#endif /* __riscv */
}
