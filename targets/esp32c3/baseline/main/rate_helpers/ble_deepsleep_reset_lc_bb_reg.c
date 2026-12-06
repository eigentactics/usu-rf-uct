/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

uint32_t ble_deepsleep_reset_lc_bb_reg(void)
{
    register uint32_t result __asm__("a0");

    /* The original leaves a0 unchanged, so the return is its entry value. */
    __asm__ volatile (
        "lui t0, 0x60026\n\t"
        "lw t1, 24(t0)\n\t"
        "lui t2, 0x3\n\t"
        "addi t2, t2, -1528\n\t"
        "or t1, t1, t2\n\t"
        "sw t1, 24(t0)"
        : "=r" (result)
        :
        : "t0", "t1", "t2", "memory"
    );

    return result;
}
