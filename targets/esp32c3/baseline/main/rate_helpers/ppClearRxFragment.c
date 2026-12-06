/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#ifdef __riscv

#endif /* __riscv */
extern uint8_t s_fragment[16];
extern void wifi_log(unsigned, unsigned, unsigned, const char *, ...);
extern uint32_t ppRecycleRxPkt(void *);

#ifdef __riscv
static const char clear_rx_fragment_log_format[]
    __asm__("pp_clear_rx_fragment_log_format") __attribute__((used)) = "clear rx fragment";

/* The empty path leaves the incoming a0 unchanged. The nonempty path
   leaves the recycler's outgoing a0 unchanged. */
__attribute__((naked))
#endif /* __riscv */
uint32_t ppClearRxFragment(void)
{
#ifndef __riscv
    void *volatile *slot = (void *volatile *)s_fragment;
    if (*slot == 0)
        return 0;
    wifi_log(6, 32, 3, "clear rx fragment");
    uint32_t r = ppRecycleRxPkt(*slot);
    *slot = 0;
    return r;
#else /* __riscv */
    __asm__(
        "addi sp, sp, -16\n\t"
        "sw s0, 8(sp)\n\t"
        "sw ra, 12(sp)\n\t"
        "lla s0, s_fragment\n\t"
        "lw a5, 0(s0)\n\t"
        "beqz a5, 1f\n\t"
        "li a0, 6\n\t"
        "li a1, 32\n\t"
        "li a2, 3\n\t"
        "lla a3, pp_clear_rx_fragment_log_format\n\t"
        "call wifi_log\n\t"
        "lw a0, 0(s0)\n\t"
        "call ppRecycleRxPkt\n\t"
        "sw zero, 0(s0)\n\t"
        "1:\n\t"
        "lw ra, 12(sp)\n\t"
        "lw s0, 8(sp)\n\t"
        "addi sp, sp, 16\n\t"
        "ret\n\t"
    );
#endif /* __riscv */
}
