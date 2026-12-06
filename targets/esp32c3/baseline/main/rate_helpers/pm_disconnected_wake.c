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
extern uint8_t g_mesh_is_started;
#ifndef __riscv
extern void wifi_rf_phy_enable(uint32_t);
extern void pm_set_state(uint32_t);
#endif /* ! __riscv */
extern void wifi_gpio_debug(uint32_t, uint32_t);

#ifdef __riscv
/*
 * The early exit leaves the incoming a0 unchanged. The wake path tail-calls
 * wifi_gpio_debug, leaving whatever that void function puts in a0.
 * Preserve both behaviors at the RV32 ABI level.
 */
__attribute__((naked))
#endif /* __riscv */
uint32_t pm_disconnected_wake(void)
{
#ifndef __riscv
    volatile uint8_t *pm = g_pm;
    if (pm[289] != 3u || g_mesh_is_started != 0)
        return 0;
    wifi_rf_phy_enable(0);
    pm[289] = 2u;
    pm_set_state(0);
    wifi_gpio_debug(3, 1);
    wifi_gpio_debug(4, 1);
    wifi_gpio_debug(5, 0);
    return 0;
#else /* __riscv */
    __asm__(
        "addi sp, sp, -16\n"
        "sw s0, 8(sp)\n"
        "lui s0, %hi(g_pm)\n"
        "addi s0, s0, %lo(g_pm)\n"
        "lbu a4, 289(s0)\n"
        "sw ra, 12(sp)\n"
        "li a5, 3\n"
        "bne a4, a5, 1f\n"
        "lui a5, %hi(g_mesh_is_started)\n"
        "lbu a5, %lo(g_mesh_is_started)(a5)\n"
        "bnez a5, 1f\n"

        "li a0, 0\n"
        "call wifi_rf_phy_enable\n"
        "li a5, 2\n"
        "li a0, 0\n"
        "sb a5, 289(s0)\n"
        "call pm_set_state\n"
        "li a1, 1\n"
        "li a0, 3\n"
        "call wifi_gpio_debug\n"
        "li a1, 1\n"
        "li a0, 4\n"
        "call wifi_gpio_debug\n"
        "lw s0, 8(sp)\n"
        "lw ra, 12(sp)\n"
        "li a1, 0\n"
        "li a0, 5\n"
        "addi sp, sp, 16\n"
        "tail wifi_gpio_debug\n"

        "1:\n"
        "lw ra, 12(sp)\n"
        "lw s0, 8(sp)\n"
        "addi sp, sp, 16\n"
        "ret\n"
    );
#endif /* __riscv */
}
