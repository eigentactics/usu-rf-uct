/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

/* The original leaves a0 unchanged; a C return expression would not
   preserve that behavior for this no-argument signature. */
__attribute__((naked))
uint32_t rf_rw_v9_le_enable(void)
{
    __asm__ volatile (
        "lui a4, 0x60031\n\t"
        "lw a5, 0(a4)\n\t"
        "ori a5, a5, 256\n\t"
        "sw a5, 0(a4)\n\t"
        "ret\n\t"
    );
}
