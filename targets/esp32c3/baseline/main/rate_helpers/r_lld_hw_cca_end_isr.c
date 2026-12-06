/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

__attribute__((naked))
uint32_t r_lld_hw_cca_end_isr(void)
{
    /* Return without changing the incoming value in a0. */
    __asm__("ret");
}
