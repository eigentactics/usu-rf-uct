/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#ifdef __riscv

__attribute__((naked))
#endif /* __riscv */
uint32_t hal_clear_sta_tsf_active_state(void)
{
#ifndef __riscv
    volatile uint32_t *reg = (volatile uint32_t *)0x6003502cu;
    *reg = *reg | 1u;
    return 0;
#else /* __riscv */
    /* The original leaves a0 unchanged. */
    __asm__(
        "lui a4, 0x60035\n\t"
        "lw a5, 44(a4)\n\t"
        "ori a5, a5, 1\n\t"
        "sw a5, 44(a4)\n\t"
        "ret"
    );
#endif /* __riscv */
}
