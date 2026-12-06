/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

/* The original leaves a0 unchanged, so preserve it across the MMIO update. */
__attribute__((naked))
uint32_t rx_buffer_ena(void)
{
    __asm__(
        "lui a4, 0x60033\n\t"
        "lw a5, 132(a4)\n\t"
        "lui a3, 0x80000\n\t"
        "or a5, a5, a3\n\t"
        "sw a5, 132(a4)\n\t"
        "ret\n\t"
    );
}
