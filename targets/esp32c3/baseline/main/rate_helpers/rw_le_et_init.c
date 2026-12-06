/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

__attribute__((naked))
uint32_t rw_le_et_init(void)
{
    /* The original returns with the incoming value of a0 unchanged. */
    __asm__ volatile (
        "lui  a5, 0x60031\n\t"
        "sw   zero, 0x22c(a5)\n\t"
        "li   a4, 2\n\t"
        "lui  a5, 0x3ffb0\n\t"
        "li   a3, 0x02000302\n\t"
        "sw   a4, 0(a5)\n\t"
        "sw   a3, 4(a5)\n\t"
        "sw   a4, 8(a5)\n\t"
        "li   a3, 0x302\n\t"
        "sw   a3, 12(a5)\n\t"
        "sw   a4, 16(a5)\n\t"
        "sw   a4, 20(a5)\n\t"
        "sw   a4, 24(a5)\n\t"
        "sw   a4, 28(a5)\n\t"
        "sw   a4, 32(a5)\n\t"
        "sw   a3, 36(a5)\n\t"
        "sw   a4, 40(a5)\n\t"
        "sw   a4, 44(a5)\n\t"
        "sw   a4, 48(a5)\n\t"
        "sw   a4, 52(a5)\n\t"
        "sw   a4, 56(a5)\n\t"
        "sw   a3, 60(a5)\n\t"
        "ret"
    );
}
