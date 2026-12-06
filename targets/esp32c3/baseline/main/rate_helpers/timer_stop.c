/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

/* The original leaves a0 unchanged, so preserve it without a C prologue. */
__attribute__((naked))
uint32_t timer_stop(void)
{
    __asm__(
        "lui a5, 0x6001f\n\t"
        "lw a4, 124(a5)\n\t"
        "ori a4, a4, 1\n\t"
        "sw a4, 124(a5)\n\t"
        "lw a4, 0(a5)\n\t"
        "lui a3, 0x80000\n\t"
        "not a3, a3\n\t"
        "and a4, a4, a3\n\t"
        "sw a4, 0(a5)\n\t"
        "ret\n\t"
    );
}
