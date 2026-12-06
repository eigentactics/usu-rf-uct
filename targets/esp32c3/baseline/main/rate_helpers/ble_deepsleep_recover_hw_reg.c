/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

uint32_t ble_deepsleep_recover_hw_reg(void)
{
    register uint32_t result __asm__("a0");

    /* The original leaves a0 unchanged, even though the prototype
       declares a return value. Capture the incoming register value. */
    __asm__ volatile (
        "mv %[result], a0\n\t"
        "lui a3, 0x60026\n\t"
        "lw a5, 24(a3)\n\t"
        "lui a4, 0xffffd\n\t"
        "addi a4, a4, 2047\n\t"
        "and a5, a5, a4\n\t"
        "sw a5, 24(a3)"
        : [result] "=r" (result)
        :
        : "a3", "a4", "a5", "memory"
    );

    return result;
}
