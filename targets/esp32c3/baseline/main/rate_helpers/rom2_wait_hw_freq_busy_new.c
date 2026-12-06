/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include "phy/phy_funcs.h"

extern uint32_t wait_freq_set_busy(void);

__attribute__((naked))
uint32_t rom2_wait_hw_freq_busy_new(void)
{
    /* Tail-call the void delay routine so its outgoing a0 is preserved. */
    __asm__ volatile (
        "addi sp, sp, -16\n\t"
        "sw ra, 12(sp)\n\t"
        "call wait_freq_set_busy\n\t"
        "lw ra, 12(sp)\n\t"
        "addi sp, sp, 16\n\t"
        "beqz a0, 1f\n\t"
        "li a0, 50\n\t"
        "tail ets_delay_us\n\t"
        "1: ret\n\t"
    );
}
