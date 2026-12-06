/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

/* The original leaves a0 unchanged, so it sets no independent return value. */
__attribute__((naked))
uint32_t r_rf_rw_v9_le_disable(void)
{
    __asm__(
        "lui  a4, 0x60031\n\t"
        "lw   a5, 0(a4)\n\t"
        "andi a5, a5, -257\n\t"
        "sw   a5, 0(a4)\n\t"
        "ret"
    );
}
