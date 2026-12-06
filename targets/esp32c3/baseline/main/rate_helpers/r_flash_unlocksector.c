/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

__attribute__((naked))
uint32_t r_flash_unlocksector(void)
{
    /* Return without modifying a0, the RV32 return-value register. */
    __asm__("ret");
}
