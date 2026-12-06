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
extern uint32_t pm_check_state(void);
extern void pm_incr_coex_active_cnt(void);
extern uint32_t pm_enable_dream_timer(void);
extern void pm_disable_dream_timer(void);
extern uint32_t pm_enable_sleep_delay_timer(void);
extern uint32_t pm_enable_active_timer(void);
#endif /* ! __riscv */

#ifndef __riscv
uint32_t pm_rx_data_process(uint32_t arg0, uint32_t arg1)
#else /* __riscv */
/* Keep the live a0 value on each return path, including timer tail calls. */
__attribute__((naked, section(".wifirxiram.48")))
uint32_t pm_rx_data_process(uint32_t arg0 __attribute__((unused)),
                            uint32_t arg1 __attribute__((unused)))
#endif /* __riscv */
{
#ifndef __riscv
    if (pm_check_state() == 0)
        return 0;
    pm_incr_coex_active_cnt();
    volatile uint8_t *pm = g_pm;
    uint8_t st = pm[1];
    if (st == 1u) {
        if (pm[26] == 0)
            return 0;
        if (arg0 != 0) {
            if (arg1 != 0) {
                pm[20] = 1u;
                return pm_enable_dream_timer();
            }
            pm[20] = 0;
            pm_disable_dream_timer();
            return pm_enable_sleep_delay_timer();
        }
        pm[20] = arg1 ? 1u : 0u;
        return 0;
    }
    if (st == 0u)
        return pm_enable_active_timer();
    return 0;
#else /* __riscv */
    __asm__(
        "addi sp, sp, -16\n"
        "sw s0, 8(sp)\n"
        "sw s1, 4(sp)\n"
        "sw ra, 12(sp)\n"
        "mv s1, a0\n"
        "mv s0, a1\n"
        "call pm_check_state\n"
        "beqz a0, 1f\n"
        "call pm_incr_coex_active_cnt\n"
        "lui a5, %hi(g_pm)\n"
        "addi a5, a5, %lo(g_pm)\n"
        "lbu a4, 1(a5)\n"
        "li a3, 1\n"
        "bne a4, a3, 5f\n"
        "lbu a3, 26(a5)\n"
        "beqz a3, 1f\n"
        "beqz s1, 3f\n"
        "beqz s0, 2f\n"
        "lw s0, 8(sp)\n"
        "lw ra, 12(sp)\n"
        "lw s1, 4(sp)\n"
        "sb a4, 20(a5)\n"
        "addi sp, sp, 16\n"
        "tail pm_enable_dream_timer\n"

        "2:\n"
        "sb zero, 20(a5)\n"
        "call pm_disable_dream_timer\n"
        "lw s0, 8(sp)\n"
        "lw ra, 12(sp)\n"
        "lw s1, 4(sp)\n"
        "addi sp, sp, 16\n"
        "tail pm_enable_sleep_delay_timer\n"

        "3:\n"
        "beqz s0, 4f\n"
        "sb a4, 20(a5)\n"
        "1:\n"
        "lw ra, 12(sp)\n"
        "lw s0, 8(sp)\n"
        "lw s1, 4(sp)\n"
        "addi sp, sp, 16\n"
        "ret\n"

        "4:\n"
        "sb zero, 20(a5)\n"
        "j 1b\n"

        "5:\n"
        "bnez a4, 1b\n"
        "lw s0, 8(sp)\n"
        "lw ra, 12(sp)\n"
        "lw s1, 4(sp)\n"
        "addi sp, sp, 16\n"
        "tail pm_enable_active_timer\n"
    );
#endif /* __riscv */
}
