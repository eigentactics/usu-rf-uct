/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

/* The original leaves a0 unchanged, so the return is its entry value. */
__attribute__((naked))
uint32_t close_peri(void)
{
    __asm__(
        "lui a5, 0x61004\n\t"
        "lui a4, 0x600c0\n\t"
        "addi a5, a5, 29\n\t"
        "sw a5, 16(a4)\n\t"
        "sw zero, 20(a4)\n\t"
        "ret\n\t"
    );
}
