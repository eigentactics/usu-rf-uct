/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

__attribute__((naked))
uint32_t rw_le_set_current_rxdecriptor(void)
{
    /* The original leaves a0 unchanged, so return with its entry value. */
    __asm__(
        "lui a4, 0x60031\n\t"
        "lw  a5, 0x22c(a4)\n\t"
        "lui a3, 0xffff8\n\t"
        "and a5, a5, a3\n\t"
        "ori a5, a5, 0x2c0\n\t"
        "sw  a5, 0x22c(a4)\n\t"
        "ret\n\t"
    );
}
