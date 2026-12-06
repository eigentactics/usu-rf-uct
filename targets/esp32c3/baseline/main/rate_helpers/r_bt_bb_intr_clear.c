/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

uint32_t r_bt_bb_intr_clear(void)
{
    register uint32_t result __asm__("a0");

    /* The original leaves a0 unchanged, so return its incoming value. */
    __asm__ volatile (
        "lui a5, 0x60011\n\t"
        "li a4, -1\n\t"
        "sw a4, 144(a5)"
        : "=r" (result)
        :
        : "a4", "a5", "memory"
    );

    return result;
}
