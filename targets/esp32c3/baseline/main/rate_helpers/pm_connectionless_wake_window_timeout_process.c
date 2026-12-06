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
extern void wifi_gpio_debug(uint32_t, uint32_t);
#ifndef __riscv
extern uint32_t pm_coex_separate_connectionless_window(void);
extern int32_t pm_get_connectionless_status(void);
extern uint32_t pm_wake_done(void);
#endif /* ! __riscv */

#ifdef __riscv
/*
 * The no-call path returns the incoming a0 unchanged. The tail calls also
 * forward the current a0, including the value left by wifi_gpio_debug.
 * Use a naked body to preserve those register effects under the RV32 ABI.
 */
__attribute__((naked))
#endif /* __riscv */
uint32_t pm_connectionless_wake_window_timeout_process(void)
{
#ifndef __riscv
    volatile uint8_t *pm = g_pm;
    if (pm[289] <= 1u && pm[14] == 0)
        return 0;
    uint32_t (*fn)(void) = (uint32_t (*)(void))g_osi_funcs_p[400 / 4];
    if (fn() != 0)
        return pm_coex_separate_connectionless_window();
    if (pm[396] == 0)
        return 0;
    if (pm_get_connectionless_status() <= 0)
        return 0;
    pm[396] = 0;
    wifi_gpio_debug(17, 1);
    return pm_wake_done();
#else /* __riscv */
    __asm__ volatile(
        "addi sp, sp, -16\n"
        "sw s0, 8(sp)\n"
        "sw ra, 12(sp)\n"
        "la s0, g_pm\n"
        "lbu a4, 289(s0)\n"
        "li a5, 1\n"
        "bltu a5, a4, 1f\n"
        "lbu a5, 14(s0)\n"
        "beqz a5, 4f\n"

        "1:\n"
        "la a5, g_osi_funcs_p\n"
        "lw a5, 0(a5)\n"
        "lw a5, 400(a5)\n"
        "jalr ra, 0(a5)\n"
        "beqz a0, 2f\n"
        "lw s0, 8(sp)\n"
        "lw ra, 12(sp)\n"
        "addi sp, sp, 16\n"
        "tail pm_coex_separate_connectionless_window\n"

        "2:\n"
        "lbu a5, 396(s0)\n"
        "beqz a5, 4f\n"
        "call pm_get_connectionless_status\n"
        "blez a0, 4f\n"
        "li a1, 1\n"
        "li a0, 17\n"
        "sb zero, 396(s0)\n"
        "call wifi_gpio_debug\n"
        "lw s0, 8(sp)\n"
        "lw ra, 12(sp)\n"
        "addi sp, sp, 16\n"
        "tail pm_wake_done\n"

        "4:\n"
        "lw s0, 8(sp)\n"
        "lw ra, 12(sp)\n"
        "addi sp, sp, 16\n"
        "ret\n"
    );
#endif /* __riscv */
}
