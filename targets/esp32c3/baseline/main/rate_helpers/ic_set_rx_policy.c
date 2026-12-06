/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#ifdef __riscv

#endif /* __riscv */
extern int hal_mac_rx_set_policy(uint32_t, uint32_t, uint32_t, uint32_t);
#ifndef __riscv
uint8_t ic_set_rx_policy(uint32_t a0, uint32_t a1, uint32_t a2, uint32_t a3)
#else /* __riscv */

/* Forward the incoming a3 unchanged, even though it is not a C parameter. */
__attribute__((naked))
uint8_t ic_set_rx_policy(uint32_t, uint32_t, uint32_t)
#endif /* __riscv */
{
#ifndef __riscv
    (void)hal_mac_rx_set_policy(a0, a1, a2, a3);
    return 1;
#else /* __riscv */
    __asm__(
        "addi sp, sp, -16\n\t"
        "sw ra, 12(sp)\n\t"
        "call hal_mac_rx_set_policy\n\t"
        "lw ra, 12(sp)\n\t"
        "li a0, 1\n\t"
        "addi sp, sp, 16\n\t"
        "ret\n\t"
    );
#endif /* __riscv */
}
