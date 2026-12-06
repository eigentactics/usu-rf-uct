/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

/* The original returns without modifying a0. */
__attribute__((naked))
uint32_t r_rf_reg_wr(void)
{
    __asm__("ret");
}
