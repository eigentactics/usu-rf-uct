/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#ifdef __riscv

#endif /* __riscv */
extern uint8_t g_pm_cfg[76];
#ifdef __riscv

__attribute__((naked))
#endif /* __riscv */
uint32_t pm_update_modem_sleep_default_params(void)
{
#ifndef __riscv
    *(volatile uint32_t *)(g_pm_cfg + 8) = 220u;
    return 0;
#else /* __riscv */
    /* The original returns with the incoming a0 unchanged. */
    __asm__ volatile (
        "lui a5, %hi(g_pm_cfg+8)\n\t"
        "li a4, 220\n\t"
        "sw a4, %lo(g_pm_cfg+8)(a5)\n\t"
        "ret"
    );
#endif /* __riscv */
}
