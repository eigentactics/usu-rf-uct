/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

/* The original leaves a0 unchanged, so preserve it across the MMIO access. */
__attribute__((naked))
uint32_t cpu_reset(void)
{
    __asm__(
        "lui a4, 0x60008\n\t"
        "lw a5, 0(a4)\n\t"
        "ori a5, a5, 32\n\t"
        "sw a5, 0(a4)\n\t"
        "ret\n\t"
    );
}
