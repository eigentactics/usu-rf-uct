/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

uint32_t ble_deepsleep_recover_hw_logic(void)
{
    /* The original leaves the incoming value of a0 unchanged. */
    register uint32_t incoming_a0 __asm__("a0");
    __asm__ volatile ("" : "=r"(incoming_a0) : : "memory");

    volatile uint32_t *const reg = (volatile uint32_t *)(uintptr_t)0x60026018u;
    uint32_t value = *reg;
    *reg = value & UINT32_C(0xfffffdf7);

    return incoming_a0;
}
