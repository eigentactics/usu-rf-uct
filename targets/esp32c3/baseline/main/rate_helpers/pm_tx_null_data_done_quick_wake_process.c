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
extern void **g_osi_funcs_p;
#ifndef __riscv
extern void sta_reset_beacon_timeout(void);
extern void hal_clear_rx_beacon_pti(void);
extern uint32_t ppCheckTxIdle(uint32_t);
extern void pm_send_nullfunc(uint32_t);
#endif /* ! __riscv */

#ifndef __riscv
uint32_t pm_tx_null_data_done_quick_wake_process(uint32_t ok)
#else /* __riscv */
/*
 * The original tests the incoming a0 even though the public prototype
 * has no parameters. A naked entry preserves that register-level behavior.
 */
__attribute__((naked))
uint32_t pm_tx_null_data_done_quick_wake_process(void)
#endif /* __riscv */
{
#ifndef __riscv
    volatile uint8_t *pm = g_pm;
    if (pm[468] == 0)
        return 1;
    if (ok != 0)
        sta_reset_beacon_timeout();
    if (pm[19] != 0) {
        pm[19] = 0;
        void (*fn)(uint32_t) = (void (*)(uint32_t))g_osi_funcs_p[412 / 4];
        fn(0);
        hal_clear_rx_beacon_pti();
        return 1;
    }
    if (pm[20] != 0)
        return 1;
    if (ppCheckTxIdle(1) != 0)
        return 1;
    if (pm[22] == 0)
        pm_send_nullfunc(1);
    return 0;
#else /* __riscv */
    __asm__ volatile (
        "addi sp, sp, -16\n\t"
        "sw ra, 12(sp)\n\t"
        "sw s0, 8(sp)\n\t"
        "sw s1, 4(sp)\n\t"

        "la s0, g_pm\n\t"
        "lbu a5, 468(s0)\n\t"
        "beqz a5, 4f\n\t"
        "beqz a0, 1f\n\t"
        "call sta_reset_beacon_timeout\n\t"

        "1:\n\t"
        "lbu s1, 19(s0)\n\t"
        "beqz s1, 2f\n\t"
        "la a5, g_osi_funcs_p\n\t"
        "lw a5, 0(a5)\n\t"
        "sb zero, 19(s0)\n\t"
        "li a0, 0\n\t"
        "lw a5, 412(a5)\n\t"
        "jalr ra, 0(a5)\n\t"
        "call hal_clear_rx_beacon_pti\n\t"
        "j 5f\n\t"

        "2:\n\t"
        "lbu s1, 20(s0)\n\t"
        "bnez s1, 4f\n\t"
        "li a0, 1\n\t"
        "call ppCheckTxIdle\n\t"
        "bnez a0, 4f\n\t"
        "lbu a5, 22(s0)\n\t"
        "bnez a5, 5f\n\t"
        "li a0, 1\n\t"
        "call pm_send_nullfunc\n\t"
        "j 5f\n\t"

        "4:\n\t"
        "li s1, 1\n\t"

        "5:\n\t"
        "lw ra, 12(sp)\n\t"
        "lw s0, 8(sp)\n\t"
        "mv a0, s1\n\t"
        "lw s1, 4(sp)\n\t"
        "addi sp, sp, 16\n\t"
        "ret\n\t"
    );
#endif /* __riscv */
}
