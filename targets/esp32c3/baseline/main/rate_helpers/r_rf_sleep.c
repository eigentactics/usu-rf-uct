/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

__attribute__((naked))
uint32_t r_rf_sleep(void)
{
    /* The original leaves the incoming value in a0 unchanged. */
    __asm__(
        "lui a4, 0x60042\n\t"
        "lw a5, 0(a4)\n\t"
        "ori a5, a5, 71\n\t"
        "sw a5, 0(a4)\n\t"
        "ret\n\t"
    );
}
