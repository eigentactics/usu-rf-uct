/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

/* The original leaves a0 unchanged, even though it has no arguments. */
__attribute__((naked))
uint32_t ble_recorrect_open(void)
{
    __asm__(
        "lui  a5, 0x60012\n\t"
        "lw   a4, -1944(a5)\n\t"
        "lui  a3, 0x2\n\t"
        "or   a4, a4, a3\n\t"
        "sw   a4, -1944(a5)\n\t"
        "lw   a4, -1944(a5)\n\t"
        "lui  a3, 0x1\n\t"
        "or   a4, a4, a3\n\t"
        "sw   a4, -1944(a5)\n\t"
        "lw   a4, -1944(a5)\n\t"
        "ori  a4, a4, 32\n\t"
        "sw   a4, -1944(a5)\n\t"
        "ret\n\t"
    );
}
