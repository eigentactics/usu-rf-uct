/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

/* The original leaves a0 unchanged, so preserve it at the ABI boundary. */
__attribute__((naked))
uint32_t rf_rw_v9_bt_disable(void)
{
    __asm__(
        "lui a4, 0x60031\n\t"
        "lw a5, 1024(a4)\n\t"
        "andi a5, a5, -257\n\t"
        "sw a5, 1024(a4)\n\t"
        "ret\n\t"
    );
}
