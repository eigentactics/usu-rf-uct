/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

/* The original leaves a0 unchanged, so it returns the incoming value of a0
   even though the C prototype has no parameters. */
__attribute__((naked))
uint32_t esp_en_reboot(void)
{
    __asm__ volatile (
        "lui  a5, 0x60008\n\t"
        "lw   a4, 148(a5)\n\t"
        "sw   zero, 148(a5)\n\t"
        "lw   a4, 152(a5)\n\t"
        "sw   zero, 152(a5)\n\t"
        "lw   a4, 156(a5)\n\t"
        "sw   zero, 156(a5)\n\t"
        "lw   a4, 160(a5)\n\t"
        "sw   zero, 160(a5)\n\t"
        "lw   a4, 144(a5)\n\t"
        "lui  a3, 0x90000\n\t"
        "addi a3, a3, -1\n\t"
        "and  a4, a4, a3\n\t"
        "lui  a3, 0x40000\n\t"
        "or   a4, a4, a3\n\t"
        "sw   a4, 144(a5)\n\t"
        "lw   a4, 144(a5)\n\t"
        "lui  a3, 0x80000\n\t"
        "or   a4, a4, a3\n\t"
        "sw   a4, 144(a5)\n\t"
        "ret\n\t"
    );
}
