/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

__attribute__((naked))
uint32_t rx_link_des(void)
{
    /* The original leaves the incoming return register (a0) unchanged. */
    __asm__(
        "lui  a5, 0x60033\n\t"
        "lw   a4, 132(a5)\n\t"
        "lui  a3, 0x80000\n\t"
        "not  a3, a3\n\t"
        "and  a4, a4, a3\n\t"
        "sw   a4, 132(a5)\n\t"
        "sw   zero, 132(a5)\n\t"
        "ret\n\t"
    );
}
