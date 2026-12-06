/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#ifdef __riscv

#endif /* __riscv */
extern uint8_t g_pm[584];
extern uint8_t g_pm_cfg[76];
extern void pm_disable_active_timer(void);
extern void pm_wake_up(void);
extern void hal_disable_sta_beacon_filter(void);

#ifdef __riscv
/*
 * The original never explicitly sets a0. It returns the incoming a0 if
 * no call is made, or the a0 left by the last call otherwise.
 */
__attribute__((naked))
#endif /* __riscv */
uint32_t pm_send_probe_start(void)
{
#ifndef __riscv
    volatile uint8_t *pm = g_pm;
    if (pm[289] <= 1u && pm[14] == 0)
        return 0;
    if (pm[16] != 0)
        return 0;
    pm_disable_active_timer();
    pm_wake_up();
    if (g_pm_cfg[2] != 0)
        hal_disable_sta_beacon_filter();
    pm[16] = 1u;
    return 0;
#else /* __riscv */
    __asm__ volatile(
        "addi sp, sp, -16\n"
        "sw s0, 8(sp)\n"
        "sw ra, 12(sp)\n"
        "lla s0, g_pm\n"
        "lbu a4, 289(s0)\n"
        "li a5, 1\n"
        "bltu a5, a4, 1f\n"
        "lbu a5, 14(s0)\n"
        "beqz a5, 3f\n"
        "1:\n"
        "lbu a5, 16(s0)\n"
        "bnez a5, 3f\n"
        "call pm_disable_active_timer\n"
        "call pm_wake_up\n"
        "lla a5, g_pm_cfg\n"
        "lbu a5, 2(a5)\n"
        "beqz a5, 2f\n"
        "call hal_disable_sta_beacon_filter\n"
        "2:\n"
        "li a5, 1\n"
        "sb a5, 16(s0)\n"
        "3:\n"
        "lw ra, 12(sp)\n"
        "lw s0, 8(sp)\n"
        "addi sp, sp, 16\n"
        "ret\n"
    );
#endif /* __riscv */
}
