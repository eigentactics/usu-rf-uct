/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

__attribute__((naked))
uint32_t rf_rw_v9_bt_enable(void)
{
    /* The original leaves the incoming return register (a0) unchanged. */
    __asm__ volatile (
        "lui a4, 0x60031\n\t"
        "lw a5, 1024(a4)\n\t"
        "ori a5, a5, 256\n\t"
        "sw a5, 1024(a4)\n\t"
        "ret"
    );
}
